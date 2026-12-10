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

