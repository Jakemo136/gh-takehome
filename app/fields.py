from app.extractor import Extraction, Occurrence

FIELD_NAMES = {
    "patient_first_name": "patient first name",
    "patient_last_name": "patient last name",
    "patient_dob": "patient date of birth",
    "ordering_provider_name": "ordering provider name",
    "ordering_provider_npi": "ordering provider NPI",
}


def build_fields(extraction: Extraction) -> dict:
    """Turn an Extraction into the five Fields, each {value, source, flagged, reasons, occurrences}."""
    name_occurrences = [_as_dict(o) for o in extraction.patient_name]
    return {
        "patient_first_name": _field(
            "patient_first_name", [o.first_name_labeled for o in extraction.patient_name if o.first_name_labeled], name_occurrences
        ),
        "patient_last_name": _field(
            "patient_last_name", [o.last_name_labeled for o in extraction.patient_name if o.last_name_labeled], name_occurrences
        ),
        "patient_dob": _from_occurrences("patient_dob", extraction.patient_dob),
        "ordering_provider_name": _from_occurrences("ordering_provider_name", extraction.ordering_provider_name),
        "ordering_provider_npi": _from_occurrences("ordering_provider_npi", extraction.ordering_provider_npi),
    }


def needs_review(fields: dict) -> bool:
    return any(field["flagged"] for field in fields.values())


def _from_occurrences(name: str, occurrences: list[Occurrence]) -> dict:
    return _field(name, [o.text for o in occurrences], [_as_dict(o) for o in occurrences])


def _field(name: str, texts: list[str], occurrences: list[dict]) -> dict:
    if not texts:
        return _flagged(occurrences, f"No {FIELD_NAMES[name]} was found in the document.")
    return {"value": texts[0], "source": "document", "flagged": False, "reasons": [], "occurrences": occurrences}


def _flagged(occurrences: list[dict], reason: str) -> dict:
    return {"value": None, "source": None, "flagged": True, "reasons": [reason], "occurrences": occurrences}


def _as_dict(occurrence: Occurrence) -> dict:
    return occurrence.model_dump(include=set(Occurrence.model_fields))
