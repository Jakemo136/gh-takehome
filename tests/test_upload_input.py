import io

import anthropic
import httpx2
import pytest
from anthropic.resources.beta.messages import Messages
from anthropic.types import Message, TextBlock, Usage
from pypdf import PdfReader, PdfWriter

from tests.conftest import blank_pdf


def send(client, headers, content, filename="order.pdf", content_type="application/pdf"):
    return client.post("/orders/upload", headers=headers, files={"file": (filename, content, content_type)})


def test_a_pdf_declared_as_octet_stream_is_accepted(client, login, claude):
    response = send(client, login(), blank_pdf(pages=2), content_type="application/octet-stream")

    assert response.status_code == 201
    assert response.json()["page_count"] == 2


def test_a_text_file_named_pdf_returns_415_and_creates_no_order(client, login, claude):
    headers = login()

    response = send(client, headers, b"Patient: Marie Curie\nDOB: 12/05/1900\n")

    assert response.status_code == 415
    assert claude.calls == []
    assert client.get("/orders", headers=headers).json() == []


def test_a_file_over_4_4_mb_returns_413_with_a_plain_message_and_creates_no_order(client, login, claude):
    headers = login()
    oversized = blank_pdf() + b"\n%" + b"x" * 4_400_000

    response = send(client, headers, oversized)

    assert response.status_code == 413
    assert "4.4 MB" in response.json()["detail"]
    assert claude.calls == []
    assert client.get("/orders", headers=headers).json() == []


def encrypted(pdf, user_password):
    writer = PdfWriter(clone_from=PdfReader(io.BytesIO(pdf)))
    writer.encrypt(user_password=user_password, owner_password="owner-only", algorithm="RC4-128")
    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def test_a_pdf_encrypted_with_an_empty_password_is_accepted(client, login, claude):
    response = send(client, login(), encrypted(blank_pdf(pages=2), user_password=""))

    assert response.status_code == 201
    assert response.json()["page_count"] == 2


def test_a_pdf_locked_with_a_real_password_returns_422_and_creates_no_order(client, login, claude):
    headers = login()

    response = send(client, headers, encrypted(blank_pdf(), user_password="secret"))

    assert response.status_code == 422
    assert claude.calls == []
    assert client.get("/orders", headers=headers).json() == []


def test_a_truncated_pdf_returns_422_and_creates_no_order(client, login, claude):
    headers = login()

    response = send(client, headers, blank_pdf()[:200])

    assert response.status_code == 422
    assert claude.calls == []
    assert client.get("/orders", headers=headers).json() == []


def test_extraction_asks_for_refusal_fallbacks_and_fits_inside_vercels_300_seconds(
    client, login, claude, monkeypatch
):
    clients = []
    fake_create = Messages.create

    def create(self, **kwargs):
        clients.append(self._client)
        return fake_create(self, **kwargs)

    monkeypatch.setattr(Messages, "create", create)

    send(client, login(), blank_pdf())

    [call] = claude.calls
    assert call["betas"] == ["server-side-fallback-2026-07-01"]
    assert call["fallbacks"] == "default"
    [anthropic_client] = clients
    assert anthropic_client.timeout * (anthropic_client.max_retries + 1) < 300


ANTHROPIC_REQUEST = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")


def reply(content, stop_reason):
    def create(self, **kwargs):
        return Message(
            id="msg_test",
            type="message",
            role="assistant",
            model=kwargs["model"],
            content=content,
            stop_reason=stop_reason,
            stop_sequence=None,
            usage=Usage(input_tokens=1, output_tokens=1),
        )

    return create


def raise_(error):
    def create(self, **kwargs):
        raise error

    return create


@pytest.mark.parametrize(
    "claude_fails",
    [
        reply([], "refusal"),
        reply([TextBlock(type="text", text='{"patient_name": "Marie Curie"}')], "end_turn"),
        reply([TextBlock(type="text", text='{"patient_name": [')], "max_tokens"),
        reply([], "end_turn"),
        raise_(anthropic.APITimeoutError(request=ANTHROPIC_REQUEST)),
        raise_(
            anthropic.InternalServerError(
                "Overloaded", response=httpx2.Response(529, request=ANTHROPIC_REQUEST), body=None
            )
        ),
    ],
    ids=["refusal", "fails-schema", "truncated", "no-text", "timeout", "api-error"],
)
def test_a_failed_extraction_saves_an_order_with_every_field_null_and_flagged(
    client, login, claude, monkeypatch, claude_fails
):
    monkeypatch.setattr(Messages, "create", claude_fails)
    headers = login()

    response = send(client, headers, blank_pdf(pages=2))

    assert response.status_code == 201
    order = response.json()
    assert order["page_count"] == 2
    assert order["needs_review"] is True
    assert len(order["fields"]) == 5
    for field in order["fields"].values():
        assert field["value"] is None
        assert field["source"] is None
        assert field["flagged"] is True
        assert field["occurrences"] == []
        [reason] = field["reasons"]
        assert "extraction failed" in reason.lower()
    assert client.get(f"/orders/{order['id']}", headers=headers).json() == order


@pytest.mark.parametrize("key", [None, "", " "], ids=["unset", "empty", "whitespace"])
def test_an_upload_without_an_api_key_returns_an_error_naming_the_key_and_creates_no_order(
    client, login, claude, monkeypatch, caplog, key
):
    if key is None:
        monkeypatch.delenv("ANTHROPIC_API_KEY")
    else:
        monkeypatch.setenv("ANTHROPIC_API_KEY", key)
    headers = login()

    response = send(client, headers, blank_pdf())

    assert response.status_code == 500
    assert "ANTHROPIC_API_KEY is missing or blank" in response.json()["detail"]
    assert "failure_type=missing_api_key" in caplog.messages[-1]
    assert claude.calls == []
    assert client.get("/orders", headers=headers).json() == []
