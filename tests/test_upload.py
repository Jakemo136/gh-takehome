import base64

import pytest

from tests.conftest import blank_pdf


def occurrence(text, label=None, page=1, confidence=0.95):
    return {"text": text, "label": label, "page": page, "confidence": confidence, "confidence_note": None}


def name_occurrence(text, first=None, last=None, label="Patient Name", page=1):
    return {**occurrence(text, label, page), "first_name_labeled": first, "last_name_labeled": last}


def clean_extraction(**overrides):
    extraction = {
        "patient_name": [name_occurrence("Marie Curie", first="Marie", last="Curie")],
        "patient_dob": [occurrence("12/05/1900", "DOB")],
        "ordering_provider_name": [occurrence("Arjun Raj D.P.M", "Prescriber Name")],
        "ordering_provider_npi": [occurrence("9182734556", "Prescriber NPI:")],
    }
    return {**extraction, **overrides}


def test_upload_without_a_token_returns_401(client, claude):
    response = client.post(
        "/orders/upload", files={"file": ("order.pdf", blank_pdf(), "application/pdf")}
    )

    assert response.status_code == 401
    assert claude.calls == []


@pytest.mark.parametrize(("configured", "sent"), [(None, "medium"), ("high", "high")])
def test_upload_sends_the_pdf_to_claude_opus_at_the_configured_effort(
    login, upload, claude, monkeypatch, configured, sent
):
    if configured:
        monkeypatch.setenv("EXTRACTION_EFFORT", configured)
    pdf = blank_pdf()

    upload(login(), pdf=pdf)

    [call] = claude.calls
    assert call["model"] == "claude-opus-5-5"
    assert call["output_config"]["effort"] == sent
    assert call["output_config"]["format"]["type"] == "json_schema"
    assert call["messages"][0]["content"][0] == {
        "type": "document",
        "source": {
            "type": "base64",
            "media_type": "application/pdf",
            "data": base64.standard_b64encode(pdf).decode(),
        },
    }


def test_upload_returns_the_sample_as_a_saved_order(login, upload, claude):
    response = upload(login(), pdf=blank_pdf(pages=3), filename="sample.pdf")

    assert response.status_code == 201
    order = response.json()
    assert set(order) == {"id", "filename", "page_count", "needs_review", "created_at", "updated_at", "fields"}
    assert order["filename"] == "sample.pdf"
    assert order["page_count"] == 3
    assert order["needs_review"] is True
    fields = order["fields"]
    assert set(fields) == {
        "patient_first_name",
        "patient_last_name",
        "patient_dob",
        "ordering_provider_name",
        "ordering_provider_npi",
    }
    assert fields["patient_dob"]["value"] == "12/05/1900"
    assert fields["patient_dob"]["source"] == "document"
    assert fields["patient_dob"]["occurrences"] == [
        {"text": "12/05/1900", "label": "Patient Date of Birth", "page": 1, "confidence": 0.96, "confidence_note": None},
        {"text": "12/05/1900", "label": "DOB", "page": 2, "confidence": 0.96, "confidence_note": None},
    ]
    assert fields["ordering_provider_name"]["value"] == "Arjun Raj D.P.M"
    assert fields["ordering_provider_name"]["flagged"] is False
    assert fields["ordering_provider_npi"]["value"] == "9182734556"
    assert len(fields["ordering_provider_npi"]["occurrences"]) == 1


def test_an_unlabeled_patient_name_leaves_first_and_last_null_and_flagged(login, upload, claude):
    fields = upload(login()).json()["fields"]

    for name_field in ("patient_first_name", "patient_last_name"):
        field = fields[name_field]
        assert field["value"] is None
        assert field["source"] is None
        assert field["flagged"] is True
        [reason] = field["reasons"]
        assert '"Marie Curie"' in reason
        assert field["occurrences"][0] == {
            "text": "Marie Curie",
            "label": "Patient Name and Address",
            "page": 1,
            "confidence": 0.97,
            "confidence_note": None,
        }
        assert len(field["occurrences"]) == 4


def test_labeled_first_and_last_names_fill_the_name_fields(login, upload, claude):
    claude.returns(clean_extraction())

    order = upload(login()).json()

    assert order["fields"]["patient_first_name"]["value"] == "Marie"
    assert order["fields"]["patient_last_name"]["value"] == "Curie"
    assert order["fields"]["patient_first_name"]["flagged"] is False
    assert order["needs_review"] is False


def test_a_field_with_no_occurrence_is_null_and_flagged(login, upload, claude):
    claude.returns(clean_extraction(ordering_provider_npi=[]))

    order = upload(login()).json()

    npi = order["fields"]["ordering_provider_npi"]
    assert npi["value"] is None
    assert npi["source"] is None
    assert npi["flagged"] is True
    [reason] = npi["reasons"]
    assert "NPI" in reason
    assert order["needs_review"] is True


def test_occurrences_that_differ_leave_the_field_null_and_flagged_naming_each(login, upload, claude):
    claude.returns(
        clean_extraction(
            patient_dob=[occurrence("12/05/1900", page=1), occurrence("12/06/1900", page=2)]
        )
    )

    dob = upload(login()).json()["fields"]["patient_dob"]

    assert dob["value"] is None
    assert dob["flagged"] is True
    [reason] = dob["reasons"]
    assert '"12/05/1900"' in reason
    assert '"12/06/1900"' in reason
