import logging
import re

import pytest
from anthropic.resources.messages import Messages


@pytest.fixture
def request_lines(caplog):
    caplog.set_level(logging.INFO)

    def lines():
        return [
            dict(pair.split("=", 1) for pair in record.getMessage().split(" "))
            for record in caplog.records
            if record.name == "app.requests"
        ]

    return lines


def register(client, email="reviewer@example.com", password="correct-horse"):
    user = client.post("/auth/register", json={"email": email, "password": password}).json()
    token = client.post("/auth/login", data={"username": email, "password": password}).json()
    return user["id"], {"Authorization": f"Bearer {token['access_token']}"}


def test_an_upload_logs_one_line_with_its_user_route_status_and_review_flag(
    client, upload, claude, request_lines
):
    user_id, headers = register(client)

    response = upload(headers)

    assert response.status_code == 201
    [line] = [line for line in request_lines() if line["route"] == "/orders/upload"]
    assert re.fullmatch(r"[0-9a-f]{32}", line["request_id"])
    assert line["user_id"] == user_id
    assert line["method"] == "POST"
    assert line["status"] == "201"
    assert int(line["latency_ms"]) >= 0
    assert line["needs_review"] == "true"
    assert line["failure_type"] == "-"


def test_a_request_without_a_token_logs_no_user_and_a_401(client, request_lines):
    client.get("/orders")

    [line] = request_lines()
    assert line["user_id"] == "-"
    assert line["method"] == "GET"
    assert line["route"] == "/orders"
    assert line["status"] == "401"
    assert line["needs_review"] == "-"


def test_an_order_route_logs_its_template_not_the_order_id(client, upload, claude, request_lines):
    _, headers = register(client)
    order_id = upload(headers).json()["id"]

    client.get(f"/orders/{order_id}", headers=headers)

    assert request_lines()[-1]["route"] == "/orders/{order_id}"


def test_an_unhandled_error_logs_its_type_and_a_500_but_not_its_message(
    client, upload, claude, request_lines, monkeypatch, caplog
):
    _, headers = register(client)

    def create(self, **kwargs):
        raise RuntimeError("Marie Curie 12/05/1900")

    monkeypatch.setattr(Messages, "create", create)

    with pytest.raises(RuntimeError):
        upload(headers)

    [line] = [line for line in request_lines() if line["route"] == "/orders/upload"]
    assert line["status"] == "500"
    assert line["failure_type"] == "RuntimeError"
    assert "Marie Curie" not in caplog.text


def test_uploading_the_sample_logs_none_of_its_values_reasons_or_filename(
    client, upload, claude, caplog
):
    caplog.set_level(logging.DEBUG)
    _, headers = register(client)

    order = upload(headers, filename="marie-curie-order.pdf").json()
    client.get(f"/orders/{order['id']}", headers=headers)
    client.get("/orders", headers=headers)

    reasons = [reason for field in order["fields"].values() for reason in field["reasons"]]
    assert reasons
    phi = ["Marie", "Curie", "12/05/1900", "Arjun Raj", "9182734556", "marie-curie-order", *reasons]
    assert [record.getMessage() for record in caplog.records if record.name == "app.requests"]
    logged = caplog.text.lower()
    for text in phi:
        assert text.lower() not in logged



def test_a_failed_extraction_logs_its_failure_type(client, upload, claude, request_lines, monkeypatch):
    from anthropic.resources.beta.messages import Messages as BetaMessages
    from anthropic.types.beta import BetaMessage, BetaUsage

    _, headers = register(client)

    def refuse(self, **kwargs):
        return BetaMessage(
            id="msg_test",
            type="message",
            role="assistant",
            model=kwargs["model"],
            content=[],
            stop_reason="refusal",
            stop_sequence=None,
            usage=BetaUsage(input_tokens=1, output_tokens=1),
        )

    monkeypatch.setattr(BetaMessages, "create", refuse)

    response = upload(headers)

    assert response.status_code == 201
    [line] = [line for line in request_lines() if line["route"] == "/orders/upload"]
    assert line["failure_type"] == "extraction_failed"
