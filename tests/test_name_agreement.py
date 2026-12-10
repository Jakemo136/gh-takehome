from datetime import date

import pytest

TODAY = date(2026, 12, 10)


@pytest.fixture(autouse=True)
def fixed_today(monkeypatch):
    monkeypatch.setattr("app.checks.utc_today", lambda: TODAY)


def occurrence(text, label=None, page=1, confidence=0.95):
    return {"text": text, "label": label, "page": page, "confidence": confidence, "confidence_note": None}


def name_occurrence(text, first=None, last=None, label="Patient Name", page=1):
    return {**occurrence(text, label, page), "first_name_labeled": first, "last_name_labeled": last}


@pytest.fixture
def names_from(login, upload, claude):
    headers = login()

    def send(*patient_name):
        claude.returns(
            {
                "patient_name": list(patient_name),
                "patient_dob": [occurrence("12/05/1950", "DOB")],
                "ordering_provider_name": [occurrence("Arjun Raj D.P.M", "Prescriber Name")],
                "ordering_provider_npi": [occurrence("1234567893", "Prescriber NPI:")],
            }
        )
        response = upload(headers)
        assert response.status_code == 201
        fields = response.json()["fields"]
        return fields["patient_first_name"], fields["patient_last_name"]

    return send


def test_unlabeled_name_that_disagrees_with_the_labeled_one_flags_both_parts(names_from):
    first, last = names_from(
        name_occurrence("Marie Curie", first="Marie", last="Curie"),
        name_occurrence("Pierre Curie", label=None, page=2),
    )

    for field in (first, last):
        assert field["value"] is None
        assert field["flagged"] is True
        assert any('"Marie Curie"' in reason and '"Pierre Curie"' in reason for reason in field["reasons"])


def test_unlabeled_name_that_agrees_with_the_labeled_one_keeps_the_parts(names_from):
    first, last = names_from(
        name_occurrence("Marie Curie", first="Marie", last="Curie"),
        name_occurrence("MRS. MARIE CURIE", label=None, page=2),
    )

    assert (first["value"], first["flagged"]) == ("Marie", False)
    assert (last["value"], last["flagged"]) == ("Curie", False)
