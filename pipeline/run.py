import json
from pathlib import Path

from pipeline.chunk import chunk_document
from pipeline.clean import clean_tickets
from pipeline.loaders import load_any, process_document

DATA = Path("data")
OUT = Path("build")
OUT.mkdir(exist_ok=True)

# --- tickets ---
raw = load_any(DATA / "past_tickets.csv")["df"]
clean = clean_tickets(raw)
clean.to_csv(OUT / "tickets_clean.csv", index=False)
pii_count = (
    clean["question"].str.contains(r"\[EMAIL\]|\[PHONE\]|\[EMP_ID\]", regex=True).sum()
)
print(f"tickets: {len(raw)} → {len(clean)} rows, {pii_count} PII-masked")

# --- documents → chunks ---
all_chunks, blocked_log, per_file = [], [], {}

for path in sorted(DATA.iterdir()):
    if path.suffix.lower() not in {".pdf", ".docx", ".txt"}:
        continue
    doc = process_document(path)
    chunks = chunk_document(doc)
    all_chunks.extend(chunks)
    per_file[doc["file"]] = len(chunks)
    if doc["blocked_content"]:
        blocked_log.append({"file": doc["file"], "blocked": doc["blocked_content"]})

with (OUT / "chunks.jsonl").open("w", encoding="utf-8") as f:
    for c in all_chunks:
        f.write(json.dumps(c, ensure_ascii=False) + "\n")

with (OUT / "blocked_injections.jsonl").open("w", encoding="utf-8") as f:
    for b in blocked_log:
        f.write(json.dumps(b, ensure_ascii=False) + "\n")

# --- report ---
print(f"\nTotal chunks: {len(all_chunks)}")
print("\nChunks per file:")
for name, n in sorted(per_file.items()):
    print(f"  {name:40s} {n}")

print("\nBlocked injections:")
for b in blocked_log:
    print(f"  {b['file']}: {len(b['blocked'])} line(s)")

print("\nSample chunks:")
for c in all_chunks[:5]:
    preview = c["text"].replace("\n", " ⏎ ")[:90]
    print(f"  [{c['file']} | {c['trust']} | {c['section'][:40]!r}]")
    print(f"    {preview}...")
