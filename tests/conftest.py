import os

import psycopg
import pytest
from fastapi.testclient import TestClient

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
