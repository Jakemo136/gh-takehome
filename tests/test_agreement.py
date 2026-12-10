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


def passing_extraction(**overrides):
    extraction = {
        "patient_name": [name_occurrence("Marie Curie", first="Marie", last="Curie")],
        "patient_dob": [occurrence("12/05/1950", "DOB")],
        "ordering_provider_name": [occurrence("Arjun Raj D.P.M", "Prescriber Name")],
        "ordering_provider_npi": [occurrence("1234567893", "Prescriber NPI:")],
    }
    return {**extraction, **overrides}


@pytest.fixture
def order_from(login, upload, claude):
    headers = login()

    def send(**overrides):
        claude.returns(passing_extraction(**overrides))
        response = upload(headers)
        assert response.status_code == 201
        return response.json()

    return send


def disagrees(field):
    return any("different values" in reason for reason in field["reasons"])


def occurrences(*texts):
    return [occurrence(text, page=page) for page, text in enumerate(texts, start=1)]


def provider(order_from, *texts):
    return order_from(ordering_provider_name=occurrences(*texts))["fields"]["ordering_provider_name"]


def dob(order_from, *texts):
    return order_from(patient_dob=occurrences(*texts))["fields"]["patient_dob"]


def npi(order_from, *texts):
    return order_from(ordering_provider_npi=occurrences(*texts))["fields"]["ordering_provider_npi"]


@pytest.mark.parametrize(
    "texts",
    [
        ("Dr. Arjun Raj", "Arjun Raj D.P.M"),
        ("ARJUN RAJ", "arjun  raj"),
        ("Dr Arjun Raj, MD", "Arjun Raj PhD"),
        ("Mr. Arjun Raj", "Arjun Raj, APRN"),
    ],
)
def test_names_that_differ_only_in_case_spacing_titles_or_credentials_agree(order_from, texts):
    field = provider(order_from, *texts)

    assert field["value"] == texts[0]
    assert field["source"] == "document"
    assert not disagrees(field)


def test_a_one_letter_difference_in_a_last_name_conflicts(order_from):
    order = order_from(
        patient_name=[
            name_occurrence("Marie Raj", first="Marie", last="Raj"),
            name_occurrence("Marie Rai", first="Marie", last="Rai", page=2),
        ]
    )

    field = order["fields"]["patient_last_name"]
    assert field["value"] is None
    assert disagrees(field)
    assert order["fields"]["patient_first_name"]["value"] == "Marie"


def test_a_middle_initial_in_only_one_name_conflicts(order_from):
    field = provider(order_from, "Arjun K. Raj", "Arjun Raj")

    assert field["value"] is None
    assert disagrees(field)


@pytest.mark.parametrize("texts", [("12/05/1950", "1950-12-05", "Dec 5, 1950"), ("1950-12-05", "12/5/1950")])
def test_dobs_that_parse_to_the_same_date_agree(order_from, texts):
    field = dob(order_from, *texts)

    assert field["value"] == texts[0]
    assert field["flagged"] is False


def test_dobs_that_parse_to_different_dates_conflict(order_from):
    field = dob(order_from, "12/05/1950", "12/06/1950")

    assert field["value"] is None
    assert disagrees(field)


def test_unparseable_dobs_compare_as_printed(order_from):
    same = dob(order_from, "unknown", "unknown")
    different = dob(order_from, "unknown", "n/a")

    assert same["value"] == "unknown"
    assert not disagrees(same)
    assert different["value"] is None
    assert disagrees(different)


def test_npis_with_the_same_digits_agree_and_keep_the_first_printed_text(order_from):
    field = npi(order_from, "123-456-7893", "1234567893")

    assert field["value"] == "123-456-7893"
    assert field["flagged"] is False


def test_npis_with_different_digits_conflict(order_from):
    field = npi(order_from, "1234567893", "1234567885")

    assert field["value"] is None
    assert disagrees(field)


def test_checks_still_run_on_every_printed_text_of_an_agreeing_field(order_from):
    field = npi(order_from, "918-273-4556", "9182734556")

    assert field["value"] == "918-273-4556"
    assert not disagrees(field)
    assert any('"918-273-4556"' in reason for reason in field["reasons"])
    assert any('"9182734556"' in reason for reason in field["reasons"])
