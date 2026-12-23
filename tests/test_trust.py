"""Unit tests for the deterministic trust layer."""

from pipeline.trust import decide


def _hit(chunk_id, file, section, score, trust="official"):
    return {
        "chunk_id": chunk_id,
        "file": file,
        "section": section,
        "score": score,
        "trust": trust,
        "text": "...",
        "page": 1,
    }


def test_version_resolution_prefers_2026():
    hits = [
        _hit("c1", "leave_policy_2026.pdf", "1. Annual leave", 0.82),
        _hit("c2", "leave_policy_2024.pdf", "1. Annual leave", 0.81),
    ]
    d = decide(hits)
    assert d.chosen_file == "leave_policy_2026.pdf"
    assert d.confidence == "high"
    assert d.should_ticket is False


def test_official_overrides_unofficial():
    hits = [
        _hit("c1", "it_faq.txt", "Q: VPN password", 0.86, trust="unofficial"),
        _hit("c2", "it_security_policy.pdf", "1. Passwords", 0.75, trust="official"),
    ]
    d = decide(hits)
    assert d.chosen_file == "it_security_policy.pdf"
    assert "official policy overrides" in d.reason


def test_low_confidence_triggers_ticket():
    hits = [
        _hit("c1", "office_info.txt", "Office Info", 0.45),
        _hit("c2", "work_from_home_policy.pdf", "2. Days allowed", 0.44),
    ]
    d = decide(hits)
    assert d.confidence == "low"
    assert d.should_ticket is True


def test_high_confidence_no_ticket():
    hits = [
        _hit(
            "c1", "travel_and_reimbursement_policy.pdf", "3. Flights and hotels", 0.60
        ),
        _hit("c2", "travel_and_reimbursement_policy.pdf", "4. Meals", 0.33),
    ]
    d = decide(hits)
    assert d.confidence == "high"
    assert d.should_ticket is False


def test_no_hits_triggers_ticket():
    d = decide([])
    assert d.confidence == "low"
    assert d.should_ticket is True
