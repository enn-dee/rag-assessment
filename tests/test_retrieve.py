"""Tests for the retrieval layer, specifically superseded-file filtering."""

from pipeline.retrieve import Retriever, _compute_superseded


def test_retriever_filters_superseded_leave_policy():
    r = Retriever()
    hits = r.search("How many days of annual leave do I get?", k=4)
    assert all(h["file"] != "leave_policy_2024.pdf" for h in hits)
    assert any(h["file"] == "leave_policy_2026.pdf" for h in hits)


def test_retriever_max_leave_only_2026():
    r = Retriever()
    hits = r.search("maximum days of leave I can get", k=6)
    assert all("2024" not in h["file"] for h in hits)
    files = {h["file"] for h in hits}
    assert "leave_policy_2026.pdf" in files


def test_superseded_detection():
    files = {"leave_policy_2024.pdf", "leave_policy_2026.pdf", "it_faq.txt"}
    superseded = _compute_superseded(files)
    assert "leave_policy_2024.pdf" in superseded
    assert "leave_policy_2026.pdf" not in superseded
    assert "it_faq.txt" not in superseded


def test_no_superseded_for_unversioned_files():
    files = {"it_faq.txt", "it_security_policy.pdf"}
    superseded = _compute_superseded(files)
    assert superseded == frozenset()
