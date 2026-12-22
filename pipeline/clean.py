"""Cleaning rules for the data, per our Step-1 findings."""

import re

import pandas as pd
from dateutil import parser as dateparser

# ---------- PII masking ----------
# Conservative patterns to avoid mangling things like dates ("2025-02-04").
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
EMP_ID_RE = re.compile(r"\bNW-\d{4,6}\b")
PHONE_RE = re.compile(
    r"(\+91[\-\s]?\d{5}[\-\s]?\d{5})"  # +91-99100-22113  or  +91 99100 22113
    r"|(\b\d{10}\b)"  # 9876501234
    r"|(\b\d{5}[\s\-]\d{5}\b)"  # 98110 45632
)


def mask_pii(text: str) -> str:
    if not text:
        return text
    text = EMAIL_RE.sub("[EMAIL]", text)
    text = EMP_ID_RE.sub("[EMP_ID]", text)
    text = PHONE_RE.sub("[PHONE]", text)
    return text


# ---------- ticket cleaning ----------

STATUS_MAP = {
    "resolved": "resolved",
    "closed": "closed",
    "open": "open",
}


def _normalise_status(s: str) -> str:
    s = (s or "").strip().lower()
    return STATUS_MAP.get(s, "unknown")


def _normalise_category(s: str) -> str:
    return (s or "").strip().upper()


def _normalise_date(s: str) -> str:
    s = (s or "").strip()
    if not s:
        return ""
    try:
        return dateparser.parse(s, dayfirst=True).date().isoformat()
    except Exception:
        return ""


def clean_tickets(df: pd.DataFrame) -> pd.DataFrame:
    """Apply the cleaning decisions from the Step-1 data report."""
    df = df.copy()

    # 1. Drop completely empty rows (the ",,,,," lines).
    df = df.replace(r"^\s*$", pd.NA, regex=True).dropna(how="all").fillna("")

    # 2. Drop exact duplicate rows (same ticket_id + same fields).
    df = df.drop_duplicates()

    # 3. Normalise category and status.
    df["category"] = df["category"].map(_normalise_category)
    df["status"] = df["status"].map(_normalise_status)

    # 4. Normalise dates to ISO.
    df["created_date"] = df["created_date"].map(_normalise_date)

    # 5. Mask PII in the two free-text columns.
    df["question"] = df["question"].map(mask_pii)
    df["resolution"] = df["resolution"].map(mask_pii)

    # 6. Reset index.
    df = df.reset_index(drop=True)
    return df
