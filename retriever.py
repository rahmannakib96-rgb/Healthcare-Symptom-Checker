"""
retriever.py
------------
Loads first-aid knowledge from .txt files in the data/ directory.

File format expected (each .txt):
    keywords: word1, word2, word3, ...
    <blank line or more text>
    <rest is the main content returned as context>

Retrieval strategy:
    1. Each document is split into small chunks (CHUNK_SIZE lines each).
    2. Every chunk is scored against the user query using:
         - File-level keyword match   (phrase match → +3, word match → +1)
         - Chunk-level word overlap   (each query word found in chunk → +2)
    3. The top TOP_K chunks (across all files) are returned, joined by a
       separator, instead of dumping the full document into the prompt.

No FAISS, no embeddings — fast pure-Python keyword scoring.
"""

import os
import re
from pathlib import Path

try:
    import PyPDF2
    HAS_PYPDF = True
except ImportError:
    HAS_PYPDF = False

# ── Constants ────────────────────────────────────────────────────────────────
DATA_DIR   = Path(__file__).parent / "data"
CHUNK_SIZE = 4    # lines per chunk  (3-5 is the sweet spot)
TOP_K      = 2    # max chunks returned to the LLM


# ── Internal helpers ─────────────────────────────────────────────────────────

def _parse_file(path: Path) -> dict | None:
    """
    Parse a single .txt or .pdf knowledge file.

    Returns a dict with:
        - 'keywords': list[str]   (from the 'keywords:' header line)
        - 'content' : str         (full file text)
        - 'chunks'  : list[str]   (CHUNK_SIZE-line windows of content)

    Returns None if the file cannot be read or is empty.
    """
    try:
        if path.suffix.lower() == ".pdf":
            if not HAS_PYPDF:
                return None
            with open(path, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                text = "\n".join(page.extract_text() for page in reader.pages if page.extract_text())
        else:
            text = path.read_text(encoding="utf-8")
        text = text.strip()
    except Exception:
        return None

    if not text:
        return None

    # Extract keywords from the first line that starts with "keywords:"
    keywords: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.lower().startswith("keywords:"):
            raw_kws = stripped.split(":", 1)[1]
            keywords = [kw.strip().lower() for kw in raw_kws.split(",") if kw.strip()]
            break

    chunks = _chunk_content(text)

    return {
        "keywords": keywords,
        "content":  text,
        "chunks":   chunks,
    }


def _chunk_content(text: str) -> list[str]:
    """
    Split *text* into non-overlapping windows of CHUNK_SIZE lines.

    Empty lines are preserved so paragraph structure is kept, but a chunk
    that is entirely whitespace is dropped.
    """
    lines  = text.splitlines()
    chunks = []
    for i in range(0, len(lines), CHUNK_SIZE):
        window = lines[i : i + CHUNK_SIZE]
        chunk  = "\n".join(window).strip()
        if chunk:
            chunks.append(chunk)
    return chunks


def _load_knowledge(directory: Path) -> dict[str, dict]:
    """
    Walk *directory* and load every .txt and .pdf file.

    Returns {stem: {keywords, content, chunks}}.
    """
    knowledge: dict[str, dict] = {}
    if not directory.is_dir():
        return knowledge

    for filepath in directory.iterdir():
        if filepath.suffix.lower() in [".txt", ".pdf"]:
            entry = _parse_file(filepath)
            if entry is not None:
                knowledge[filepath.stem] = entry

    return knowledge


def _tokenize(text: str) -> set[str]:
    """Lower-case word tokens, stripping punctuation."""
    return set(re.findall(r"[a-z]+", text.lower()))


def _score_file(query_lower: str, keywords: list[str]) -> int:
    """
    Score a whole document against the query using its declared keywords.

    - Full keyword phrase present in query  → +3
    - Any individual word of keyword in query → +1
    """
    total = 0
    for kw in keywords:
        if kw in query_lower:
            total += 3
        elif any(word in query_lower for word in kw.split()):
            total += 1
    return total


def _score_chunk(query_tokens: set[str], chunk: str) -> int:
    """
    Score a single chunk against the query using token-level overlap.

    Each query word that appears in the chunk text → +2.
    Stop-words are intentionally kept so medically significant short words
    (e.g. 'no', 'do', 'if') are not silently discarded.
    """
    chunk_tokens = _tokenize(chunk)
    overlap = query_tokens & chunk_tokens
    return len(overlap) * 2


# ── Module-level knowledge base (loaded once at import time) ─────────────────
_KNOWLEDGE: dict[str, dict] = _load_knowledge(DATA_DIR)


# ── Public API ───────────────────────────────────────────────────────────────

def reload() -> None:
    """Force a reload of all .txt and .pdf files from data/. Useful during development."""
    global _KNOWLEDGE
    _KNOWLEDGE = _load_knowledge(DATA_DIR)


def list_topics() -> list[str]:
    """Return the names of all loaded knowledge topics (file stems)."""
    return list(_KNOWLEDGE.keys())


def retrieve(query: str) -> str | None:
    """
    Return the most relevant chunk(s) from the knowledge base for *query*.

    Strategy
    --------
    1. For each document, compute a file-level score from declared keywords.
    2. For each chunk inside that document, compute a chunk-level word-overlap
       score and combine with the file score.
    3. Collect all (combined_score, chunk_text) pairs across all files.
    4. Sort descending and return the top TOP_K chunks joined by a separator.

    Returns None if no chunk scores above zero.
    """
    if not _KNOWLEDGE:
        return None

    q_lower  = query.lower()
    q_tokens = _tokenize(q_lower)

    scored: list[tuple[int, str]] = []

    for entry in _KNOWLEDGE.values():
        file_score = _score_file(q_lower, entry["keywords"])

        for chunk in entry["chunks"]:
            chunk_score    = _score_chunk(q_tokens, chunk)
            combined_score = file_score + chunk_score
            if combined_score > 0:
                scored.append((combined_score, chunk))

    if not scored:
        return None

    # Sort by score descending; use chunk text as tie-breaker for stability
    scored.sort(key=lambda t: t[0], reverse=True)

    top_chunks = [chunk for _, chunk in scored[:TOP_K]]
    return "\n\n---\n\n".join(top_chunks)
