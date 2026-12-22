"""Embed every chunk in build/chunks.jsonl and store vectors in FAISS."""

import json
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
BUILD = Path("build")


def build_index() -> None:
    with (BUILD / "chunks.jsonl").open(encoding="utf-8") as f:
        chunks = [json.loads(line) for line in f]

    print(f"Embedding {len(chunks)} chunks with {MODEL_NAME} …")
    model = SentenceTransformer(MODEL_NAME)

    texts = [c["text"] for c in chunks]
    vectors = model.encode(
        texts,
        normalize_embeddings=True,
        show_progress_bar=True,
    )
    vectors = np.asarray(vectors, dtype="float32")

    # Cosine similarity on unit vectors == inner product, so use IndexFlatIP.
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    faiss.write_index(index, str(BUILD / "index.faiss"))

    # FAISS only stores vectors — the sidecar remembers which chunk each row is.
    with (BUILD / "index_meta.jsonl").open("w", encoding="utf-8") as f:
        for c in chunks:
            f.write(
                json.dumps(
                    {
                        "chunk_id": c["chunk_id"],
                        "file": c["file"],
                        "page": c["page"],
                        "section": c["section"],
                        "trust": c["trust"],
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )

    print(
        f"Saved build/index.faiss "
        f"({vectors.shape[0]} vectors × {vectors.shape[1]} dims)"
    )
    print("Saved build/index_meta.jsonl")


if __name__ == "__main__":
    build_index()
