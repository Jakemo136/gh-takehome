import anthropic
import httpx2
import pytest
from anthropic.resources.beta.messages import Messages

CLEAN = {
    "patient_first_name": "Marie",
    "patient_last_name": "Curie",
    "patient_dob": "11/07/1967",
    "ordering_provider_name": "Pierre Curie",
    "ordering_provider_npi": "1234567893",
}


@pytest.fixture
def failed_order(client, login, upload, claude, monkeypatch):
    """An Order whose extraction timed out: five null Fields, each Flagged."""

    def timeout(self, **kwargs):
        raise anthropic.APITimeoutError(request=httpx2.Request("POST", "https://api.anthropic.com/v1/messages"))

    monkeypatch.setattr(Messages, "create", timeout)
    headers = login()
    order = upload(headers).json()
    assert order["needs_review"] is True
    return headers, order


def patch(client, headers, order, body):
    return client.patch(f"/orders/{order['id']}", json=body, headers=headers)


def test_a_patched_field_is_user_sourced_and_keeps_its_occurrences(client, login, upload, claude):
    headers = login()
    order = upload(headers).json()

    patched = patch(client, headers, order, {"patient_first_name": "Marie"}).json()

    field = patched["fields"]["patient_first_name"]
    assert field["source"] == "user"
    assert field["occurrences"] == order["fields"]["patient_first_name"]["occurrences"]


def test_patch_clears_the_flag_on_a_clean_value(client, failed_order):
    headers, order = failed_order

    field = patch(client, headers, order, {"patient_dob": "11/07/1967"}).json()["fields"]["patient_dob"]

    assert field == {"value": "11/07/1967", "source": "user", "flagged": False, "reasons": [], "occurrences": []}


def test_a_bad_npi_typed_by_hand_stays_flagged_with_the_check_reason(client, failed_order):
    headers, order = failed_order

    field = patch(client, headers, order, {"ordering_provider_npi": "1234567890"}).json()["fields"][
        "ordering_provider_npi"
    ]

    assert field["value"] == "1234567890"
    assert field["flagged"] is True
    assert len(field["reasons"]) == 1
    assert "Extraction failed" not in field["reasons"][0]


def test_patching_all_five_fields_clean_clears_needs_review(client, failed_order):
    headers, order = failed_order

    partly = patch(client, headers, order, {"patient_first_name": "Marie"}).json()
    done = patch(client, headers, order, CLEAN).json()
    reread = client.get(f"/orders/{order['id']}", headers=headers).json()

    assert partly["needs_review"] is True
    assert done["needs_review"] is False
    assert reread["needs_review"] is False


@pytest.mark.parametrize("body", [{"patient_middle_name": "Sk"}, {"patient_first_name": ""}])
def test_an_unknown_field_or_empty_value_is_rejected(client, failed_order, body):
    headers, order = failed_order

    assert patch(client, headers, order, body).status_code == 422


def test_the_docs_example_for_patch_sends_one_field_not_all_five(client):
    schema = client.get("/openapi.json").json()

    patch = schema["paths"]["/orders/{order_id}"]["patch"]
    assert schema["components"]["schemas"]["FieldValues"]["examples"] == [{"patient_first_name": "Marie"}]
    assert "only the Fields you change" in patch["description"]
