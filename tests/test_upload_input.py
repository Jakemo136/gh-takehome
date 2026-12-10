import io

from anthropic.resources.beta.messages import Messages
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
