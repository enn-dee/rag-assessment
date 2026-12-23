"""Load the FAISS index and search it with cosine similarity.

Filters out chunks from superseded documents (e.g. leave_policy_2024.pdf
when leave_policy_2026.pdf exists). This prevents a broad question like
"maximum days of leave" from mixing sections from both versions.
"""

import json
import re
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
BUILD = Path("build")


def _compute_superseded(files: set[str]) -> frozenset[str]:
    """Return files superseded by a newer version of the same name.

    Pattern: <stem>_<YYYY>.<ext> — older year with same stem+ext is superseded.
    E.g. leave_policy_2024.pdf is superseded by leave_policy_2026.pdf.
    """
    superseded = set()
    for f in files:
        m = re.match(r"^(.+)_(\d{4})(\.\w+)$", f)
        if not m:
            continue
        stem, year, ext = m.group(1), int(m.group(2)), m.group(3)
        for other in files:
            m2 = re.match(rf"^{re.escape(stem)}_(\d{{4}}){re.escape(ext)}$", other)
            if m2 and int(m2.group(1)) > year:
                superseded.add(f)
                break
    return frozenset(superseded)


class Retriever:
    def __init__(self) -> None:
        self.model = SentenceTransformer(MODEL_NAME)
        self.index = faiss.read_index(str(BUILD / "index.faiss"))

        with (BUILD / "chunks.jsonl").open(encoding="utf-8") as f:
            self.chunks = {}
            for line in f:
                c = json.loads(line)
                self.chunks[c["chunk_id"]] = c

        with (BUILD / "index_meta.jsonl").open(encoding="utf-8") as f:
            self.meta = [json.loads(line) for line in f]

        self._superseded = _compute_superseded({m["file"] for m in self.meta})

    def search(self, query: str, k: int = 4) -> list[dict]:
        qv = self.model.encode([query], normalize_embeddings=True)
        qv = np.asarray(qv, dtype="float32")

        # Over-fetch to compensate for superseded chunks we'll filter out.
        oversample = min(k * 3, self.index.ntotal)
        scores, indices = self.index.search(qv, oversample)

        results: list[dict] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx == -1:
                continue
            m = self.meta[idx]
            if m["file"] in self._superseded:
                continue
            chunk = self.chunks[m["chunk_id"]]
            results.append(
                {
                    "score": round(float(score), 4),
                    "chunk_id": m["chunk_id"],
                    "file": m["file"],
                    "page": m["page"],
                    "section": m["section"],
                    "trust": m["trust"],
                    "text": chunk["text"],
                }
            )
            if len(results) >= k:
                break
        return results
