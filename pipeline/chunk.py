"""Chunking pipeline: turn cleaned documents into retrieval-ready chunks."""

import hashlib
import re

MAX_CHARS = 800  # max chunk size (characters)
OVERLAP = 100  # overlap when we must split an oversized chunk
MIN_CHARS = 30  # chunks shorter than this get merged forward

# Matches "1. Section title" style headers (numbered, capitalised)
NUMBERED_RE = re.compile(r"^\s*\d+\.\s+[A-Z]", re.MULTILINE)
# Matches FAQ question lines
FAQ_Q_RE = re.compile(r"^Q:", re.MULTILINE)


def _hash(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


def _split_oversized(text: str, max_chars: int, overlap: int) -> list[str]:
    if len(text) <= max_chars:
        return [text]
    pieces, start = [], 0
    while start < len(text):
        end = min(start + max_chars, len(text))
        pieces.append(text[start:end])
        if end >= len(text):
            break
        start = end - overlap
    return pieces


def _split_faq(text: str) -> list[str]:
    positions = [m.start() for m in FAQ_Q_RE.finditer(text)]
    if not positions:
        return _split_paragraphs(text)
    chunks = []
    for i, start in enumerate(positions):
        end = positions[i + 1] if i + 1 < len(positions) else len(text)
        chunks.append(text[start:end].strip())
    return chunks


def _split_numbered(text: str) -> list[str] | None:
    matches = list(NUMBERED_RE.finditer(text))
    if len(matches) < 2:  # not numbered → use fallback
        return None
    chunks = []
    if matches[0].start() > 0:
        intro = text[: matches[0].start()].strip()
        if intro:
            chunks.append(intro)
    for i, m in enumerate(matches):
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        chunks.append(text[start:end].strip())
    return chunks


def _split_paragraphs(text: str) -> list[str]:
    paras = [p.strip() for p in text.split("\n\n") if p.strip()]
    merged, buf = [], ""
    for p in paras:
        if not buf:
            buf = p
        elif len(buf) + len(p) + 2 <= MAX_CHARS:
            buf = buf + "\n\n" + p
        else:
            merged.append(buf)
            buf = p
    if buf:
        merged.append(buf)
    return merged


def _merge_tiny(chunks: list[str], min_chars: int) -> list[str]:
    """Merge chunks below min_chars forward into the next chunk."""
    result, i = [], 0
    while i < len(chunks):
        c = chunks[i]
        while len(c) < min_chars and i + 1 < len(chunks):
            i += 1
            c = c + "\n\n" + chunks[i]
        result.append(c)
        i += 1
    return result


def _extract_section(text: str) -> str:
    first = text.split("\n", 1)[0].strip()
    return first if 0 < len(first) <= 80 else ""


def chunk_document(doc: dict) -> list[dict]:
    """Turn a cleaned document (from process_document) into chunks with metadata."""
    is_faq = doc["file"] == "it_faq.txt"
    out, seen_ids = [], set()

    for page in doc["pages"]:
        text = page["text"].strip()
        if not text:
            continue

        if is_faq:
            blocks = _split_faq(text)
        else:
            blocks = _split_numbered(text)
            if blocks is None:
                blocks = _split_paragraphs(text)

        blocks = _merge_tiny(blocks, MIN_CHARS)
        pieces = []
        for b in blocks:
            pieces.extend(_split_oversized(b, MAX_CHARS, OVERLAP))

        for piece in pieces:
            piece = piece.strip()
            if len(piece) < MIN_CHARS:
                continue
            cid = _hash(f"{doc['file']}|{page['page']}|{piece}")
            if cid in seen_ids:
                continue
            seen_ids.add(cid)
            out.append(
                {
                    "chunk_id": cid,
                    "text": piece,
                    "file": doc["file"],
                    "page": page["page"],
                    "trust": doc["trust"],
                    "section": _extract_section(piece),
                }
            )
    return out
