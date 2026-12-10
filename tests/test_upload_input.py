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
