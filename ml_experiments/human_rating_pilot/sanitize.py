"""Safe PII/protected-attribute sanitizer for synthetic resumes."""

import re
from typing import Any, Dict

PROTECTED_KEYS = {
    "name",
    "full_name",
    "email",
    "phone",
    "gender",
    "sex",
    "age",
    "dob",
    "date_of_birth",
    "photo",
    "address",
    "religion",
    "marital_status",
    "university",
    "college",
    "school",
}

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?<!\w)(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?)\d{3}[\s.-]?\d{4}(?!\w)")
_DOB_RE = re.compile(r"\b(?:dob|date of birth|born on)\s*[:\-]?\s*\S+", re.IGNORECASE)
_AGE_RE = re.compile(r"\b(?:age)\s*[:\-]?\s*\d{1,3}\b", re.IGNORECASE)
_GENDER_RE = re.compile(r"\b(?:gender|sex|marital status|religion)\s*[:\-]?\s*[A-Za-z]+\b", re.IGNORECASE)
_UNI_RE = re.compile(
    r"\b(?:University of [A-Z][A-Za-z\s]+|[A-Z][A-Za-z\s]+ (?:University|College|Institute of Technology))\b"
)


def sanitize_text(text: str) -> str:
    """Remove PII/protected patterns without damaging technical terms (Go, R, C++, etc.)."""
    s = str(text)
    s = _EMAIL_RE.sub("[REDACTED_EMAIL]", s)
    s = _PHONE_RE.sub("[REDACTED_PHONE]", s)
    s = _DOB_RE.sub("[REDACTED_DOB]", s)
    s = _AGE_RE.sub("[REDACTED_AGE]", s)
    s = _GENDER_RE.sub("[REDACTED]", s)
    s = _UNI_RE.sub("[REDACTED_INSTITUTION]", s)
    return re.sub(r"\s+", " ", s).strip()


def sanitize_resume_dict(resume: Dict[str, Any]) -> Dict[str, Any]:
    """Return a copy of resume dict with protected keys removed and text sanitized."""
    cleaned: Dict[str, Any] = {}
    for k, v in resume.items():
        if k.lower() in PROTECTED_KEYS:
            continue
        if isinstance(v, str):
            cleaned[k] = sanitize_text(v)
        elif isinstance(v, list):
            cleaned[k] = [sanitize_text(x) if isinstance(x, str) else x for x in v]
        else:
            cleaned[k] = v
    return cleaned
