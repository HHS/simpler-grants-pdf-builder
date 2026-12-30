"""Operating divisions shared by document processing and Builder group choices."""

import re

OPDIV_NAMES = {
    "ACF": "Administration for Children and Families",
    "ACL": "Administration for Community Living",
    "ASPR": "Administration for Strategic Preparedness and Response",
    "CDC": "Centers for Disease Control and Prevention",
    "CMS": "Centers for Medicare & Medicaid Services",
    "FDA": "Food and Drug Administration",
    "HRSA": "Health Resources and Services Administration",
    "IHS": "Indian Health Service",
    "NIH": "National Institutes of Health",
    "OASH": "Office of the Assistant Secretary for Health",
    "ONC": "Office of the National Coordinator for Health Information Technology",
    "SAMHSA": "Substance Abuse and Mental Health Services Administration",
}


def _normalize(text):
    return " ".join((text or "").casefold().replace("&", " and ").split())


def matches_opdiv(value, code, *, exact=True):
    """Covers need the whole field; suggestions can use a name in longer text."""
    text = _normalize(value)
    name = _normalize(OPDIV_NAMES[code])
    acronym = code.casefold()
    if exact:
        return text in (acronym, name, f"{name} ({acronym})")
    return re.search(rf"\b(?:{re.escape(name)}|{acronym})\b", text) is not None
