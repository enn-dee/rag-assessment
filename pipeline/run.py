from pathlib import Path

from pipeline.clean import clean_tickets
from pipeline.loaders import load_any, process_document

DATA = Path("data")

# --- tickets ---
raw = load_any(DATA / "past_tickets.csv")["df"]
print(f"tickets rows before: {len(raw)}")

clean = clean_tickets(raw)
print(f"tickets rows after : {len(clean)}")

# Show what PII masking caught
masked = (
    raw[raw["question"] != clean.loc[raw.index, "question"]]
    if len(raw) == len(clean)
    else None
)
print("\nRows where question changed due to masking:")
for i, row in clean.iterrows():
    if (
        "[EMAIL]" in row["question"]
        or "[PHONE]" in row["question"]
        or "[EMP_ID]" in row["question"]
    ):
        print(f"  {row['ticket_id']}: {row['question']}")

print("\nStatus values after cleaning:")
print(clean["status"].value_counts().to_string())

print("\nDate samples:")
print(clean["created_date"].head(8).to_string())


DATA = Path("data")

# --- documents: load, clean, report ---
for path in sorted(DATA.iterdir()):
    if path.suffix.lower() not in {".pdf", ".docx", ".txt"}:
        continue
    doc = process_document(path)
    print(
        f"{doc['file']:35s} trust={doc['trust']:11s} "
        f"pages={len(doc['pages'])} "
        f"blocked={len(doc['blocked_content'])}"
    )
    for line in doc["blocked_content"]:
        print(f"    BLOCKED: {line[:80]}...")
