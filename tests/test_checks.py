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
    """Every value here passes every Check, so a test changes only the one it is about."""
    extraction = {
        "patient_name": [name_occurrence("Marie Curie", first="Marie", last="Curie")],
        "patient_dob": [occurrence("12/05/1950", "DOB")],
        "ordering_provider_name": [occurrence("Arjun Raj D.P.M", "Prescriber Name")],
        "ordering_provider_npi": [occurrence("1234567893", "Prescriber NPI:")],
    }
    return {**extraction, **overrides}


@pytest.fixture
def order_from(login, upload, claude):
    def send(**overrides):
        claude.returns(passing_extraction(**overrides))
        response = upload(login())
        assert response.status_code == 201
        return response.json()

    return send


def npi(order_from, text):
    return order_from(ordering_provider_npi=[occurrence(text)])["fields"]["ordering_provider_npi"]


def test_an_order_whose_values_pass_every_check_needs_no_review(order_from):
    order = order_from()

    assert order["needs_review"] is False
    assert all(field["flagged"] is False for field in order["fields"].values())


def test_the_sample_npi_is_flagged_for_check_digit_and_issued_range_and_kept(order_from):
    order = order_from(ordering_provider_npi=[occurrence("9182734556")])

    field = order["fields"]["ordering_provider_npi"]
    assert field["value"] == "9182734556"
    assert field["source"] == "document"
    assert field["flagged"] is True
    check_digit, issued_range = field["reasons"]
    assert '"9182734556"' in check_digit
    assert "check digit" in check_digit
    assert '"9182734556"' in issued_range
    assert "outside the issued range" in issued_range
    assert "invalid" not in issued_range
    assert order["needs_review"] is True


@pytest.mark.parametrize("text", ["123-456-7893", "123 456 7893", "1234-567 893"])
def test_spaces_and_dashes_in_an_npi_are_not_flagged(order_from, text):
    field = npi(order_from, text)

    assert field["value"] == text
    assert field["flagged"] is False
    assert field["reasons"] == []


def test_a_dashed_sample_npi_is_flagged_only_for_its_digits(order_from):
    field = npi(order_from, "918-273-4556")

    assert field["value"] == "918-273-4556"
    check_digit, issued_range = field["reasons"]
    assert "check digit" in check_digit
    assert "outside the issued range" in issued_range


@pytest.mark.parametrize("text", ["12345678931", "123456789", "12345678A3", "1234567893."])
def test_an_npi_that_is_not_exactly_ten_digits_is_flagged(order_from, text):
    field = npi(order_from, text)

    assert field["value"] == text
    assert field["flagged"] is True
    [reason] = field["reasons"]
    assert f'"{text}"' in reason
    assert "10 digits" in reason


def test_an_npi_that_fails_luhn_is_flagged_for_its_check_digit(order_from):
    field = npi(order_from, "1234567890")

    [reason] = field["reasons"]
    assert '"1234567890"' in reason
    assert "check digit" in reason


def test_a_9_leading_npi_with_a_good_check_digit_is_flagged_only_for_range(order_from):
    field = npi(order_from, "9182734555")

    [reason] = field["reasons"]
    assert '"9182734555"' in reason
    assert "outside the issued range" in reason
