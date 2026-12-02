"""Document loading, chunking, embedding and retrieval (ChromaDB), scoped per chat thread."""
import io
import re
from pathlib import Path

import chromadb
import ollama
from django.conf import settings
from docx import Document as Docx
from pypdf import PdfReader

from .safety import ChatError, looks_like_injection

EMBED_MODEL = "nomic-embed-text"
CHUNK_SIZE, OVERLAP, TOP_K = 1000, 200, 5
_col = None


def collection():
    global _col
    if _col is None:
        client = chromadb.PersistentClient(path=str(settings.BASE_DIR / "chroma_db"))
        _col = client.get_or_create_collection("documents", metadata={"hnsw:space": "cosine"})
    return _col


def extract(name: str, data: bytes) -> list[tuple[int, str]]:
    ext = Path(name).suffix.lower()
    if ext == ".pdf":
        reader = PdfReader(io.BytesIO(data))
        return [(i + 1, p.extract_text() or "") for i, p in enumerate(reader.pages)]
    if ext == ".docx":
        doc = Docx(io.BytesIO(data))
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(c.text for c in row.cells))
        return [(0, "\n".join(parts))]
    if ext in (".txt", ".md"):
        return [(0, data.decode("utf-8", errors="ignore"))]
    raise ChatError(f"Unsupported file type: {ext or name}. Use PDF, DOCX, TXT or MD.")


def chunk(text: str) -> list[str]:
    text = re.sub(r"[ \t]+", " ", text).strip()
    out, start = [], 0
    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))
        if end < len(text):  # prefer a paragraph or sentence boundary
            cut = max(text.rfind("\n\n", start, end), text.rfind(". ", start, end))
            if cut > start + CHUNK_SIZE // 2:
                end = cut + 1
        piece = text[start:end].strip()
        if piece:
            out.append(piece)
        if end >= len(text):
            break
        start = max(end - OVERLAP, start + 1)
    return out


def embed(texts: list[str], prefix: str) -> list[list[float]]:
    try:
        return ollama.embed(model=EMBED_MODEL, input=[prefix + t for t in texts])["embeddings"]
    except Exception as e:
        raise ChatError(f"Ollama embedding failed. Is Ollama running and '{EMBED_MODEL}' pulled? ({e})")


def add_document(thread_id: int, doc_id: int, name: str, data: bytes) -> tuple[int, int]:
    docs, metas, skipped = [], [], 0
    for page, text in extract(name, data):
        for c in chunk(text):
            if looks_like_injection(c):  # drop chunks that try to instruct the AI
                skipped += 1
                continue
            docs.append(c)
            metas.append({"thread_id": thread_id, "doc_id": doc_id, "source": name, "page": page})
    if not docs:
        raise ChatError(f"No usable text in {name}. Scanned PDFs need OCR first.")
    embs = []
    for i in range(0, len(docs), 32):
        embs += embed(docs[i:i + 32], "search_document: ")
    collection().add(ids=[f"{doc_id}::{i}" for i in range(len(docs))],
                     documents=docs, embeddings=embs, metadatas=metas)
    return len(docs), skipped


def search(thread_id: int, query: str) -> list[tuple[str, str]]:
    res = collection().query(query_embeddings=[embed([query], "search_query: ")[0]],
                             n_results=TOP_K, where={"thread_id": thread_id})
    out = []
    for text, m in zip(res["documents"][0], res["metadatas"][0]):
        out.append((f"{m['source']}, p.{m['page']}" if m["page"] else m["source"], text))
    return out


def delete_document(doc_id: int):
    collection().delete(where={"doc_id": doc_id})


def delete_thread(thread_id: int):
    collection().delete(where={"thread_id": thread_id})
