import re
from datetime import date

from app import checks
from app.extractor import Extraction, Occurrence

FIELD_NAMES = {
    "patient_first_name": "patient first name",
    "patient_last_name": "patient last name",
    "patient_dob": "patient date of birth",
    "ordering_provider_name": "ordering provider name",
    "ordering_provider_npi": "ordering provider NPI",
}

HONORIFICS = {"dr", "mr", "mrs", "ms", "miss"}
CREDENTIALS = {"md", "do", "dpm", "np", "pa", "rn", "aprn", "phd"}

# Taken from GenHealth's fax-intake-routing skill. Claude's Confidence is uncalibrated.
CONFIDENCE_THRESHOLD = 0.7


def build_fields(extraction: Extraction, today: date | None = None) -> dict:
    """Turn an Extraction into the five Fields, each {value, source, flagged, reasons, occurrences}.

    Never guesses: a Field holds a value only when every Occurrence agrees, and that value is
    the first Occurrence's text as printed.
    """
    today = today or checks.utc_today()
    first_names = [o.first_name_labeled for o in extraction.patient_name]
    last_names = [o.last_name_labeled for o in extraction.patient_name]
    return {
        "patient_first_name": _name_part("patient_first_name", extraction, first_names, today),
        "patient_last_name": _name_part("patient_last_name", extraction, last_names, today),
        "patient_dob": _field(
            "patient_dob", [o.text for o in extraction.patient_dob], _as_dicts(extraction.patient_dob), today
        ),
        "ordering_provider_name": _field(
            "ordering_provider_name",
            [o.text for o in extraction.ordering_provider_name],
            _as_dicts(extraction.ordering_provider_name),
            today,
        ),
        "ordering_provider_npi": _field(
            "ordering_provider_npi",
            [o.text for o in extraction.ordering_provider_npi],
            _as_dicts(extraction.ordering_provider_npi),
            today,
        ),
    }


def needs_review(fields: dict) -> bool:
    return any(field["flagged"] for field in fields.values())


def _name_part(name: str, extraction: Extraction, labeled_parts: list[str | None], today: date) -> dict:
    """First and last name come only from parts the document labels; a full name is never split."""
    occurrences = _as_dicts(extraction.patient_name)
    labeled = [part for part in labeled_parts if part is not None]
    is_labeled = [o.first_name_labeled is not None or o.last_name_labeled is not None for o in extraction.patient_name]
    if any(is_labeled) and not all(is_labeled):
        # Ticket 10: an unlabeled Occurrence's full name must match the labeled ones, or a
        # different printed name would slip past while the labeled parts are saved clean.
        texts = [o["text"] for o in occurrences]
        if len({_comparison_key(name, text) for text in texts}) > 1:
            disagreeing = _flagged(
                occurrences, f"The document prints the patient name differently: {_quoted(texts)}."
            )
            return _checked(disagreeing, name, labeled, today)
    if labeled or not occurrences:
        return _field(name, labeled, occurrences, today)
    texts = [o["text"] for o in occurrences]
    unlabeled = _flagged(
        occurrences,
        f"The document prints the patient name as {_quoted(texts)} and does not label which part "
        "is the first name and which is the last.",
    )
    return _checked(unlabeled, name, texts, today)


def _field(name: str, texts: list[str], occurrences: list[dict], today: date) -> dict:
    if not texts:
        return _flagged(occurrences, f"No {FIELD_NAMES[name]} was found in the document.")
    if len({_comparison_key(name, text) for text in texts}) > 1:
        field = _flagged(occurrences, f"The document shows different values for the {FIELD_NAMES[name]}: {_quoted(texts)}.")
    else:
        field = {"value": texts[0], "source": "document", "flagged": False, "reasons": [], "occurrences": occurrences}
    return _checked(field, name, texts, today)


def _comparison_key(name: str, text: str):
    """What two printed texts must share to agree. Used only to compare, never stored."""
    if name == "patient_dob":
        return checks._read_dob(text) or text
    if name == "ordering_provider_npi":
        return checks._npi_digits(text)
    words = re.findall(r"[^\W_]+", re.sub(r"['.\u2019]", "", text.lower()))
    if words and words[0] in HONORIFICS:
        words = words[1:]
    while words and words[-1] in CREDENTIALS:
        words = words[:-1]
    return tuple(words)


def _checked(field: dict, name: str, texts: list[str], today: date) -> dict:
    """Every Check runs on every distinct text, so a conflict that emptied the Field still shows a bad value."""
    found = [reason for text in dict.fromkeys(texts) for reason in checks.reasons(name, text, today)]
    found += [_low_confidence_reason(o) for o in field["occurrences"] if o["confidence"] < CONFIDENCE_THRESHOLD]
    if not found:
        return field
    return {**field, "flagged": True, "reasons": field["reasons"] + found}


def _low_confidence_reason(occurrence: dict) -> str:
    return occurrence["confidence_note"] or (
        f"Claude's confidence in reading \"{occurrence['text']}\" is {occurrence['confidence']}, "
        f"under the {CONFIDENCE_THRESHOLD} review threshold."
    )


def _flagged(occurrences: list[dict], reason: str) -> dict:
    return {"value": None, "source": None, "flagged": True, "reasons": [reason], "occurrences": occurrences}


def _quoted(texts) -> str:
    return ", ".join(f'"{text}"' for text in dict.fromkeys(texts))


def _as_dicts(occurrences: list[Occurrence]) -> list[dict]:
    """Drop the labeled name parts so every Occurrence has the API's five keys."""
    return [o.model_dump(include=set(Occurrence.model_fields)) for o in occurrences]


def failed_fields(why: str) -> dict:
    """The five Fields of an Order whose extraction failed: all null, each Flagged saying why."""
    reason = f"Extraction failed because {why}. Read this value from the document."
    return {name: _flagged([], reason) for name in FIELD_NAMES}


def user_field(name: str, value: str, occurrences: list[dict], today: date | None = None) -> dict:
    """A Field a reviewer typed: only the Checks on that value can Flag it, never the document's Flags."""
    reasons = checks.reasons(name, value, today or checks.utc_today())
    return {"value": value, "source": "user", "flagged": bool(reasons), "reasons": reasons, "occurrences": occurrences}
