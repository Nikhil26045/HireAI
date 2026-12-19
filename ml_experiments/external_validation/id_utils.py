"""Exact text-cleaning and MD5 ID functions from audit Notebook 01."""

import hashlib
import re


def clean_text(text: str) -> str:
    """Normalize non-breaking spaces and whitespace, matching 01_data_preparation.ipynb."""
    text = str(text).replace("\u00a0", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def make_id(text: str, prefix: str) -> str:
    """Return prefix + first 10 hex digits of MD5(cleaned_text)."""
    return prefix + hashlib.md5(text.encode("utf-8")).hexdigest()[:10]
