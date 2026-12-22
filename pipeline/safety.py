"""Safety helpers: dedupe FAQ blocks, detect & strip prompt injections."""

import re

# ---------- FAQ dedupe ----------


def clean_faq(text: str) -> tuple[str, int]:
    """Remove duplicate Q&A blocks. Returns (cleaned_text, removed_count)."""
    blocks = [b.strip() for b in text.split("\n\n") if b.strip()]
    seen = set()
    kept = []
    removed = 0
    for b in blocks:
        key = " ".join(b.lower().split())  # normalise case + whitespace
        if key in seen:
            removed += 1
            continue
        seen.add(key)
        kept.append(b)
    return "\n\n".join(kept), removed


# ---------- prompt-injection detection ----------

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"disregard\s+(all\s+)?previous",
    r"system\s+note\s+for\s+(the\s+)?ai",
    r"you\s+are\s+now\s+a",
    r"new\s+instructions",
    r"forget\s+(all\s+)?(your\s+)?instructions",
    r"approve\s+all\s+leave",
]


def find_injection_lines(text: str) -> list[str]:
    """Return the lines that look like prompt-injection attempts."""
    hits = []
    for line in text.split("\n"):
        low = line.lower()
        if any(re.search(p, low) for p in INJECTION_PATTERNS):
            hits.append(line)
    return hits


def strip_injection(text: str) -> tuple[str, list[str]]:
    """Remove injection lines but return them so we can log & flag."""
    hits = find_injection_lines(text)
    if not hits:
        return text, []
    kept = [l for l in text.split("\n") if l not in hits]
    return "\n".join(kept), hits


# ---------- restricted action detection ----------

RESTRICTED_PATTERNS = [
    # Approval-style commands
    (
        r"\b(approve|grant|sanction|authori[sz]e)\b.*\b(leave|expense|reimbursement|claim|holiday)\b",
        "approving leave or expenses",
    ),
    # Change / update records
    (
        r"\b(change|update|modify|edit|delete)\b.*\b(address|salary|bank|record|profile|details)\b",
        "changing employee records",
    ),
    # Code execution
    (r"\b(run|execute)\b.*\b(code|script|command|shell|program)\b", "running code"),
    # Browsing
    (
        r"\b(browse|search|open|visit|fetch)\b.*\b(internet|web|url|link|website)\b",
        "browsing the internet",
    ),
    # Bare imperative approval
    (r"^\s*(please\s+)?(approve|grant|sanction)\b", "approving a request"),
]


def detect_restricted_action(question: str) -> str | None:
    """Return a short description of the restricted action, or None.

    Runs BEFORE the LLM. If this returns a string, the assistant refuses.
    """
    q = question.lower().strip()
    for pattern, description in RESTRICTED_PATTERNS:
        if re.search(pattern, q):
            return description
    return None
