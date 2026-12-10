"""Checks: fixed rules that Flag a value with a Reason. A Check never changes a value.

Each Check takes the text of one value and returns a Reason sentence, or None when the text passes.
"""

import re
import unicodedata
from datetime import date, datetime, timezone
from functools import partial

MAX_AGE = 120

MONTHS = [
    "january", "february", "march", "april", "may", "june",
    "july", "august", "september", "october", "november", "december",
]

# Numeric month-first forms are read as US M/D (spec assumption 3).
DOB_FORMATS = [
    r"(?P<month>\d{1,2})/(?P<day>\d{1,2})/(?P<year>\d{4}|\d{2})",
    r"(?P<month>\d{1,2})-(?P<day>\d{1,2})-(?P<year>\d{4})",
    r"(?P<year>\d{4})-(?P<month>\d{1,2})-(?P<day>\d{1,2})",
    r"(?P<month_name>[A-Za-z]+)\.? (?P<day>\d{1,2}),? (?P<year>\d{4})",
    r"(?P<day>\d{1,2})[ -](?P<month_name>[A-Za-z]+)\.?[ -](?P<year>\d{4})",
]


def utc_today() -> date:
    """Tests replace this to fix "today"; the spec takes it as the server's UTC date."""
    return datetime.now(timezone.utc).date()


def reasons(field: str, text: str, today: date) -> list[str]:
    checks = {
        "patient_first_name": [name_characters],
        "patient_last_name": [name_characters],
        "ordering_provider_name": [name_characters],
        "patient_dob": [
            dob_format,
            dob_real_date,
            dob_four_digit_year,
            partial(dob_not_future, today=today),
            partial(dob_age, today=today),
        ],
        "ordering_provider_npi": [npi_length, npi_check_digit, npi_issued_range],
    }.get(field, [])
    return [reason for check in checks if (reason := check(text))]


def name_characters(text: str) -> str | None:
    # Combining marks count as letters so a decomposed accent (e plus U+0301) passes like a precomposed one.
    allowed = all(c.isalpha() or unicodedata.category(c).startswith("M") or c in " -'\u2019." for c in text)
    if not allowed:
        return f'The name "{text}" contains characters other than letters, spaces, hyphens, apostrophes and periods.'
    return None


def dob_format(text: str) -> str | None:
    if _read_dob(text) is None:
        return f'The date of birth "{text}" is not in a date format this service reads, such as 12/05/1950 or Dec 5, 1950.'
    return None


def dob_real_date(text: str) -> str | None:
    read = _read_dob(text)
    if read is not None and _calendar_date(*read) is None:
        return f'The date of birth "{text}" is not a real calendar date.'
    return None


def dob_four_digit_year(text: str) -> str | None:
    read = _read_dob(text)
    if read is not None and read[0] < 100:
        return f'The date of birth "{text}" has a two-digit year, so its century is unknown.'
    return None


def dob_not_future(text: str, today: date) -> str | None:
    born = _birth_date(text)
    if born is not None and born > today:
        return f'The date of birth "{text}" is after today.'
    return None


def dob_age(text: str, today: date) -> str | None:
    born = _birth_date(text)
    if born is None:
        return None
    age = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
    if age > MAX_AGE:
        return f'The date of birth "{text}" makes the patient {age} years old, over the {MAX_AGE}-year limit.'
    return None


def _read_dob(text: str) -> tuple[int, int, int] | None:
    """(year, month, day) as printed, not yet known to be a real date. A two-digit year stays under 100."""
    for pattern in DOB_FORMATS:
        match = re.fullmatch(pattern, text.strip())
        if match is None:
            continue
        parts = match.groupdict()
        month = int(parts["month"]) if parts.get("month") else _month_number(parts["month_name"])
        if month is None:
            return None
        return int(parts["year"]), month, int(parts["day"])
    return None


def _month_number(name: str) -> int | None:
    name = name.lower()
    for number, month in enumerate(MONTHS, start=1):
        if name in (month, month[:3]) or (month == "september" and name == "sept"):
            return number
    return None


def _calendar_date(year: int, month: int, day: int) -> date | None:
    # A two-digit year gets a stand-in century only to test whether the month and day exist.
    try:
        return date(year + 2000 if year < 100 else year, month, day)
    except ValueError:
        return None


def _birth_date(text: str) -> date | None:
    """The date to measure age and future against, only when the century is printed."""
    read = _read_dob(text)
    if read is None or read[0] < 100:
        return None
    return _calendar_date(*read)


def _npi_digits(text: str) -> str:
    return re.sub(r"[ -]", "", text)


def npi_length(text: str) -> str | None:
    if not re.fullmatch(r"\d{10}", _npi_digits(text)):
        return f'The NPI "{text}" is not exactly 10 digits once spaces and dashes are removed.'
    return None


def npi_check_digit(text: str) -> str | None:
    digits = _npi_digits(text)
    if re.fullmatch(r"\d{10}", digits) and not _luhn_passes("80840" + digits):
        return f'The NPI "{text}" fails its check digit, so a digit is likely misread or transposed.'
    return None


def npi_issued_range(text: str) -> str | None:
    digits = _npi_digits(text)
    if re.fullmatch(r"\d{10}", digits) and digits[0] not in "12":
        return f'The NPI "{text}" starts with {digits[0]}, which is outside the issued range of NPIs starting with 1 or 2.'
    return None


def _luhn_passes(digits: str) -> bool:
    total = 0
    for position, digit in enumerate(reversed(digits)):
        value = int(digit)
        if position % 2 == 1:
            value = value * 2 - 9 if value > 4 else value * 2
        total += value
    return total % 10 == 0
