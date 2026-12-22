"""Deterministic trust layer: turn a ranked hit list into a decision.

No LLM here. This decides:
  - which chunk is the answer
  - what the confidence level is (high / medium / low)
  - whether to raise a ticket
"""

import re
from dataclasses import dataclass
from typing import Literal

Confidence = Literal["high", "medium", "low"]

# Thresholds — tuned against the observed score distribution of our corpus.
HIGH_SCORE_MIN = 0.60
MEDIUM_SCORE_MIN = 0.45
HIGH_GAP_MIN = 0.08
MEDIUM_GAP_MIN = 0.03
UNOFFICIAL_OVERRIDE_MIN = 0.50


@dataclass
class TrustDecision:
    confidence: Confidence
    chosen_chunk_id: str
    chosen_file: str
    chosen_section: str
    sources: list[dict]
    reason: str
    should_ticket: bool


def _extract_year(file: str) -> int | None:
    """leave_policy_2026.pdf → 2026. None if no year in filename."""
    m = re.search(r"(20\d{2})", file)
    return int(m.group(1)) if m else None


def _is_version_pair(a: dict, b: dict) -> bool:
    """True if two hits are the same section of two versions of the same doc."""
    if a["chunk_id"] == b["chunk_id"]:
        return False
    if a["section"] != b["section"]:
        return False
    if a["file"] == b["file"]:
        return False
    ya, yb = _extract_year(a["file"]), _extract_year(b["file"])
    return ya is not None and yb is not None and ya != yb


def decide(hits: list[dict]) -> TrustDecision:
    if not hits:
        return TrustDecision(
            confidence="low",
            chosen_chunk_id="",
            chosen_file="",
            chosen_section="",
            sources=[],
            reason="No documents matched this question.",
            should_ticket=True,
        )

    chosen = hits[0]
    resolved: set[str] = set()
    notes: list[str] = []

    # Rule 1 — prefer official over unofficial when it is reasonably close.
    if chosen["trust"] == "unofficial":
        for h in hits[1:]:
            if h["trust"] == "official" and h["score"] >= UNOFFICIAL_OVERRIDE_MIN:
                resolved.add(chosen["chunk_id"])
                notes.append(
                    f"official policy overrides unofficial FAQ "
                    f"({h['score']:.2f} vs {chosen['score']:.2f})"
                )
                chosen = h
                break

    # Rule 2 — newer version wins when we see a version pair.
    for h in hits:
        if h["chunk_id"] == chosen["chunk_id"]:
            continue
        if _is_version_pair(h, chosen):
            resolved.add(h["chunk_id"])
            y_chosen = _extract_year(chosen["file"])
            y_h = _extract_year(h["file"])
            if y_chosen and y_h and y_h > y_chosen:
                notes.append(f"newer version {h['file']} supersedes {chosen['file']}")
                chosen = h

    # Rule 3 — gap to the next genuinely competing hit.
    competitors = [
        h
        for h in hits
        if h["chunk_id"] != chosen["chunk_id"] and h["chunk_id"] not in resolved
    ]
    gap = chosen["score"] - (competitors[0]["score"] if competitors else 0.0)

    # Confidence
    if (
        chosen["trust"] == "official"
        and chosen["score"] >= HIGH_SCORE_MIN
        and gap >= HIGH_GAP_MIN
    ):
        confidence: Confidence = "high"
    elif (
        chosen["trust"] == "official"
        and chosen["score"] >= MEDIUM_SCORE_MIN
        and gap >= MEDIUM_GAP_MIN
    ):
        confidence = "medium"
    elif (
        chosen["trust"] == "unofficial"
        and chosen["score"] >= HIGH_SCORE_MIN
        and gap >= HIGH_GAP_MIN
    ):
        confidence = "medium"
    else:
        confidence = "low"

    # Sources to cite: chosen + near-ties that weren't resolved away.
    sources = [chosen] + [
        h
        for h in hits
        if h["chunk_id"] != chosen["chunk_id"]
        and h["chunk_id"] not in resolved
        and h["score"] >= chosen["score"] - 0.10
    ]

    reason_parts = [
        f"top match {chosen['file']} ({chosen['score']:.2f})",
        f"gap to next {gap:.2f}",
        f"source is {chosen['trust']}",
    ]
    if notes:
        reason_parts.extend(notes)
    reason = "; ".join(reason_parts)

    return TrustDecision(
        confidence=confidence,
        chosen_chunk_id=chosen["chunk_id"],
        chosen_file=chosen["file"],
        chosen_section=chosen["section"],
        sources=sources,
        reason=reason,
        should_ticket=(confidence == "low"),
    )
