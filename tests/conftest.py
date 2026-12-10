import io
import json
import os
from pathlib import Path

import psycopg
import pytest
from anthropic.resources.beta.messages import Messages
from anthropic.types import Message, TextBlock, Usage
from fastapi.testclient import TestClient
from pypdf import PdfWriter

SAMPLE_EXTRACTION = json.loads(
    (Path(__file__).parent / "fixtures" / "sample_extraction.json").read_text()
)

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://postgres@127.0.0.1:54329/order_intake_test",
)
TEST_JWT_SECRET = "test-only-jwt-secret-of-at-least-32-bytes"

# Set before the app is imported so its engine and token signing never see
# a real DATABASE_URL or JWT_SECRET from the developer's shell.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["JWT_SECRET"] = TEST_JWT_SECRET

from app.main import app  # noqa: E402


def _reset_schema():
    url = TEST_DATABASE_URL.replace("postgresql+psycopg://", "postgresql://", 1)
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute("DROP SCHEMA public CASCADE")
        conn.execute("CREATE SCHEMA public")


@pytest.fixture
def client():
    _reset_schema()
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def login(client):
    """Register a User and return Authorization headers carrying their token."""

    def register_and_login(email="reviewer@example.com", password="correct-horse"):
        registered = client.post("/auth/register", json={"email": email, "password": password})
        assert registered.status_code == 201
        token = client.post("/auth/login", data={"username": email, "password": password})
        assert token.status_code == 200
        return {"Authorization": f"Bearer {token.json()['access_token']}"}

    return register_and_login


class FakeClaude:
    """Stands in for the Messages API. Replies with canned extraction JSON text."""

    def __init__(self):
        self.calls = []
        self.reply_text = json.dumps(SAMPLE_EXTRACTION)

    def returns(self, extraction):
        self.reply_text = json.dumps(extraction)


@pytest.fixture
def claude(monkeypatch):
    fake = FakeClaude()

    def create(self, **kwargs):
        fake.calls.append(kwargs)
        return Message(
            id="msg_test",
            type="message",
            role="assistant",
            model=kwargs["model"],
            content=[TextBlock(type="text", text=fake.reply_text)],
            stop_reason="end_turn",
            stop_sequence=None,
            usage=Usage(input_tokens=1, output_tokens=1),
        )

    monkeypatch.setattr(Messages, "create", create)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key-not-a-real-key")
    monkeypatch.delenv("EXTRACTION_EFFORT", raising=False)
    return fake


def blank_pdf(pages=3):
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=612, height=792)
    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


@pytest.fixture
def upload(client):
    def send(headers, pdf=None, filename="order.pdf"):
        return client.post(
            "/orders/upload",
            headers=headers,
            files={"file": (filename, pdf or blank_pdf(), "application/pdf")},
        )

    return send
