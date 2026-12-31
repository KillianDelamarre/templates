# /// script
# requires-python = ">=3.12"
# dependencies = ["httpx2>=2.18", "numpy>=2.0"]
# ///
"""Answers questions from your own notes and documents, with a local AI model. Nothing leaves your computer.

uv run recipes/search_documents.py notes/ "What did we decide about pricing?"

It needs Ollama with two models: one that finds related text, and one that answers.
ollama pull nomic-embed-text && ollama pull qwen3.5

It reads .md and .txt files. For PDFs, use pdf_to_text.py first. It remembers what it read in documents.db, so
only new and changed files take time.
"""

import os
import sqlite3
import sys
from pathlib import Path

import httpx2 as httpx
import numpy as np

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
MODEL = os.environ.get("MODEL", "qwen3.5")
FINDER = "nomic-embed-text"
PART_LENGTH = (
    1500  # Characters. Long enough to make sense alone, short enough to be about one thing.
)


def call(path: str, **body: object) -> dict:
    return httpx.post(f"{OLLAMA_URL}{path}", json=body, timeout=300).raise_for_status().json()


def embed(texts: list[str], kind: str) -> np.ndarray:
    """Turns texts into lists of numbers that are close together when the meaning is."""
    # This model wants to know which side of the search a text is on. Others don't.
    rows = call("/api/embed", model=FINDER, input=[f"{kind}: {text}" for text in texts])[
        "embeddings"
    ]
    vectors = np.array(rows, dtype=np.float32)
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def split(text: str) -> list[str]:
    """Cuts between paragraphs where possible."""
    parts, current = [], ""
    for paragraph in text.split("\n\n"):
        if current and len(current) + len(paragraph) > PART_LENGTH:
            parts.append(current)
            current = ""
        current += paragraph + "\n\n"
        while len(current) > PART_LENGTH * 2:
            parts.append(current[:PART_LENGTH])
            current = current[PART_LENGTH:]
    return [part.strip() for part in [*parts, current] if part.strip()]


def index(db: sqlite3.Connection, folder: Path) -> None:
    """Reads new and changed files, and forgets deleted ones."""
    db.execute(
        "create table if not exists parts (path text, changed real, content text, vector blob)"
    )
    files = {
        str(p): p.stat().st_mtime
        for p in folder.rglob("*")
        if p.suffix in {".md", ".txt"} and p.is_file()
    }
    known = dict(db.execute("select path, changed from parts"))
    for path in known.keys() | files.keys():
        if known.get(path) == files.get(path):
            continue
        parts = split(Path(path).read_text(errors="replace")) if path in files else []
        vectors = embed(parts, "search_document") if parts else []
        with db:  # Both or neither, so stopping halfway does no harm.
            db.execute("delete from parts where path = ?", [path])
            rows = [
                (path, files[path], part, v.tobytes())
                for part, v in zip(parts, vectors, strict=True)
            ]
            db.executemany("insert into parts values (?, ?, ?, ?)", rows)


def find(db: sqlite3.Connection, question: str, limit: int = 5) -> list[tuple[str, str]]:
    """The parts closest to the question, as (path, text)."""
    rows = db.execute("select path, content, vector from parts").fetchall()
    if not rows:
        raise SystemExit("There are no .md or .txt files with text in that folder.")
    vectors = np.stack([np.frombuffer(row[2], dtype=np.float32) for row in rows])
    scores = vectors @ embed([question], "search_query")[0]
    return [rows[i][:2] for i in np.argsort(-scores)[:limit]]


def answer(question: str, found: list[tuple[str, str]]) -> str:
    sources = "\n\n".join(f"[{path}]\n{text}" for path, text in found)
    prompt = (
        "Answer the question using only these documents, and name the ones you used. "
        f"If they don't contain the answer, say so.\n\n{sources}\n\nQuestion: {question}"
    )
    messages = [{"role": "user", "content": prompt}]
    # Ollama drops what doesn't fit in num_ctx without a warning.
    return call(
        "/api/chat", model=MODEL, messages=messages, stream=False, options={"num_ctx": 8192}
    )["message"]["content"]


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit('Usage: uv run recipes/search_documents.py FOLDER "question"')
    folder = Path(sys.argv[1]).resolve()
    if not folder.is_dir():
        raise SystemExit(f"There is no folder {folder}")
    try:
        with sqlite3.connect("documents.db") as db:
            index(db, folder)
            found = find(db, sys.argv[2])
        print(answer(sys.argv[2], found))
        print("\nLooked at:", *sorted({path for path, _ in found}), sep="\n  ")
    except httpx.HTTPStatusError as error:
        raise SystemExit(f"Ollama refused: {error.response.text}") from error
    except httpx.TransportError as error:
        raise SystemExit(f"Can't reach Ollama at {OLLAMA_URL}. Is it running?") from error
