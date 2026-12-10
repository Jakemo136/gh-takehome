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
    headers = login()

    def send(**overrides):
        claude.returns(passing_extraction(**overrides))
        response = upload(headers)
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


def dob(order_from, *texts):
    return order_from(patient_dob=[occurrence(text) for text in texts])["fields"]["patient_dob"]


@pytest.mark.parametrize(
    "text",
    ["12/5/1950", "12/05/1950", "12-5-1950", "1950-12-05", "Dec 5, 1950", "December 5 1950", "5 Dec 1950", "05-DEC-1950"],
)
def test_a_date_of_birth_in_an_accepted_format_is_not_flagged(order_from, text):
    field = dob(order_from, text)

    assert field["value"] == text
    assert field["flagged"] is False
    assert field["reasons"] == []


def test_the_sample_date_of_birth_is_flagged_for_age_and_kept_as_printed(order_from):
    order = order_from(patient_dob=[occurrence("12/05/1900"), occurrence("12/05/1900", page=2)])

    field = order["fields"]["patient_dob"]
    assert field["value"] == "12/05/1900"
    assert field["flagged"] is True
    [reason] = field["reasons"]
    assert '"12/05/1900"' in reason
    assert "126" in reason
    assert "120" in reason
    assert order["needs_review"] is True


def test_an_impossible_date_is_flagged_and_kept_as_printed(order_from):
    field = dob(order_from, "2/30/24")

    assert field["value"] == "2/30/24"
    impossible, two_digit_year = field["reasons"]
    assert '"2/30/24"' in impossible
    assert "not a real calendar date" in impossible
    assert "two-digit year" in two_digit_year


def test_a_two_digit_year_is_flagged(order_from):
    field = dob(order_from, "12/5/50")

    assert field["value"] == "12/5/50"
    [reason] = field["reasons"]
    assert '"12/5/50"' in reason
    assert "two-digit year" in reason


def test_a_date_of_birth_after_today_is_flagged(order_from):
    field = dob(order_from, "12/11/2026")

    [reason] = field["reasons"]
    assert '"12/11/2026"' in reason
    assert "after today" in reason


def test_a_date_of_birth_of_today_is_not_flagged(order_from):
    assert dob(order_from, "12/10/2026")["flagged"] is False


def test_an_age_of_exactly_120_is_not_flagged_and_121_is(order_from):
    assert dob(order_from, "12/10/1906")["flagged"] is False

    [reason] = dob(order_from, "12/10/1905")["reasons"]
    assert "121" in reason


@pytest.mark.parametrize("text", ["next Tuesday", "05/12", "1950/12/05", "Decembre 5 1950"])
def test_a_date_of_birth_in_no_accepted_format_is_flagged(order_from, text):
    field = dob(order_from, text)

    assert field["value"] == text
    [reason] = field["reasons"]
    assert f'"{text}"' in reason
    assert "not in a date format" in reason


def test_checks_run_on_every_occurrence_even_when_they_conflict(order_from):
    field = dob(order_from, "12/05/1950", "2/30/24")

    assert field["value"] is None
    conflict, impossible, two_digit_year = field["reasons"]
    assert '"12/05/1950", "2/30/24"' in conflict
    assert '"2/30/24"' in impossible
    assert '"2/30/24"' in two_digit_year


@pytest.mark.parametrize(("first", "last"), [("José", "Núñez"), ("Mary-Kate", "O'Brien"), ("J.", "St. John")])
def test_a_name_of_letters_spaces_hyphens_apostrophes_and_periods_is_not_flagged(order_from, first, last):
    fields = order_from(patient_name=[name_occurrence(f"{first} {last}", first=first, last=last)])["fields"]

    assert fields["patient_first_name"]["value"] == first
    assert fields["patient_first_name"]["flagged"] is False
    assert fields["patient_last_name"]["value"] == last
    assert fields["patient_last_name"]["flagged"] is False


def test_a_patient_name_with_a_digit_is_flagged_and_kept(order_from):
    fields = order_from(patient_name=[name_occurrence("Mar1e Curie", first="Mar1e", last="Curie")])["fields"]

    first = fields["patient_first_name"]
    assert first["value"] == "Mar1e"
    [reason] = first["reasons"]
    assert '"Mar1e"' in reason
    assert fields["patient_last_name"]["flagged"] is False


def test_an_ordering_provider_name_with_a_symbol_is_flagged(order_from):
    field = order_from(ordering_provider_name=[occurrence("Arjun Raj; MD")])["fields"]["ordering_provider_name"]

    assert field["value"] == "Arjun Raj; MD"
    [reason] = field["reasons"]
    assert '"Arjun Raj; MD"' in reason


def test_a_low_confidence_occurrence_flags_its_field_with_its_note_and_keeps_the_value(order_from):
    unsure = {**occurrence("1234567893"), "confidence": 0.55, "confidence_note": "The fourth digit is smudged."}

    order = order_from(ordering_provider_npi=[unsure])

    field = order["fields"]["ordering_provider_npi"]
    assert field["value"] == "1234567893"
    assert field["flagged"] is True
    assert field["reasons"] == ["The fourth digit is smudged."]
    assert order["needs_review"] is True


def test_a_low_confidence_occurrence_without_a_note_still_flags_its_field(order_from):
    order = order_from(patient_dob=[{**occurrence("12/05/1950"), "confidence": 0.4}])

    field = order["fields"]["patient_dob"]
    assert field["flagged"] is True
    assert field["reasons"] == ["Claude's confidence in reading \"12/05/1950\" is 0.4, under the 0.7 review threshold."]


def test_confidence_of_exactly_0_7_does_not_flag(order_from):
    order = order_from(ordering_provider_name=[{**occurrence("Arjun Raj D.P.M"), "confidence": 0.7}])

    assert order["fields"]["ordering_provider_name"]["flagged"] is False
