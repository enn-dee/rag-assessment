"""Load the FAISS index and search it with cosine similarity."""

import json
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
BUILD = Path("build")


class Retriever:
    """One instance is reused across requests: the model loads once."""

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

    def search(self, query: str, k: int = 4) -> list[dict]:
        qv = self.model.encode([query], normalize_embeddings=True)
        qv = np.asarray(qv, dtype="float32")

        scores, indices = self.index.search(qv, k)

        results: list[dict] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx == -1:
                continue
            m = self.meta[idx]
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
        return results
