"""Pytest fixtures: temp DB, TestClient, mocked LLM."""

import os
import tempfile
from pathlib import Path

# ---- env MUST be set before importing backend.main ----
_tmp = tempfile.mkdtemp()
os.environ["DB_PATH"] = str(Path(_tmp) / "test.db")
os.environ["ADMIN_KEY"] = "test-admin-key"
os.environ["LLM_BACKEND"] = "groq"
os.environ["GROQ_API_KEY"] = "test-key-never-used"
os.environ["GROQ_MODEL"] = "test-model"
os.environ["HF_HUB_OFFLINE"] = "1"

import pytest
from fastapi.testclient import TestClient

from backend import main as backend_main


@pytest.fixture
def client(monkeypatch):
    """Fresh DB + fresh rate-limit buckets + mocked LLM for every test."""

    # Mock the raw Groq HTTP call. Everything above it (generate_answer,
    # restricted-action detection, ticket path) still runs for real.
    def fake_call_groq(system_prompt, user_prompt, model):
        return "[MOCKED ANSWER]"

    monkeypatch.setattr("pipeline.answer._call_groq", fake_call_groq)

    # Fresh DB
    db_path = Path(os.environ["DB_PATH"])
    if db_path.exists():
        db_path.unlink()
    backend_main.init_db()

    # Clear in-memory rate limiter
    backend_main._buckets.clear()

    return TestClient(backend_main.app)


@pytest.fixture
def admin_headers():
    return {"X-Admin-Key": "test-admin-key"}
