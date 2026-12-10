from app.extractor import Extraction, Occurrence

FIELD_NAMES = {
    "patient_first_name": "patient first name",
    "patient_last_name": "patient last name",
    "patient_dob": "patient date of birth",
    "ordering_provider_name": "ordering provider name",
    "ordering_provider_npi": "ordering provider NPI",
}


def build_fields(extraction: Extraction) -> dict:
    """Turn an Extraction into the five Fields, each {value, source, flagged, reasons, occurrences}.

    Never guesses: a Field holds a value only when every Occurrence prints the same text.
    """
    return {
        "patient_first_name": _name_part(
            "patient_first_name", extraction, [o.first_name_labeled for o in extraction.patient_name]
        ),
        "patient_last_name": _name_part(
            "patient_last_name", extraction, [o.last_name_labeled for o in extraction.patient_name]
        ),
        "patient_dob": _field("patient_dob", [o.text for o in extraction.patient_dob], _as_dicts(extraction.patient_dob)),
        "ordering_provider_name": _field(
            "ordering_provider_name",
            [o.text for o in extraction.ordering_provider_name],
            _as_dicts(extraction.ordering_provider_name),
        ),
        "ordering_provider_npi": _field(
            "ordering_provider_npi",
            [o.text for o in extraction.ordering_provider_npi],
            _as_dicts(extraction.ordering_provider_npi),
        ),
    }


def needs_review(fields: dict) -> bool:
    return any(field["flagged"] for field in fields.values())


def _name_part(name: str, extraction: Extraction, labeled_parts: list[str | None]) -> dict:
    """First and last name come only from parts the document labels; a full name is never split."""
    occurrences = _as_dicts(extraction.patient_name)
    labeled = [part for part in labeled_parts if part is not None]
    if labeled or not occurrences:
        return _field(name, labeled, occurrences)
    printed = _quoted(o["text"] for o in occurrences)
    return _flagged(
        occurrences,
        f"The document prints the patient name as {printed} and does not label which part "
        "is the first name and which is the last.",
    )


def _field(name: str, texts: list[str], occurrences: list[dict]) -> dict:
    if not texts:
        return _flagged(occurrences, f"No {FIELD_NAMES[name]} was found in the document.")
    if len(set(texts)) > 1:
        return _flagged(occurrences, f"The document shows different values for the {FIELD_NAMES[name]}: {_quoted(texts)}.")
    return {"value": texts[0], "source": "document", "flagged": False, "reasons": [], "occurrences": occurrences}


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
