"""
RAG (retrieval-augmented generation) over the learner's notes:
chunk the notes, embed the chunks, store the vectors, retrieve the closest ones.
"""
from __future__ import annotations

from django.conf import settings
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.vectorstores import InMemoryVectorStore

from muse.embeddings import LocalEmbeddings
from muse.providers import UnknownProvider

MIN_SCORE = 0.1  # below this cosine similarity a chunk is not about the question


def chunk_text(text: str, *, max_words: int = 80, overlap: int = 20) -> list[str]:
    if not 0 <= overlap < max_words:
        raise ValueError("overlap must be at least 0 and smaller than max_words")
    words = text.split()
    chunks = []
    step = max_words - overlap
    for start in range(0, len(words), step):
        chunks.append(" ".join(words[start:start + max_words]))
        if start + max_words >= len(words):
            break
    return chunks


def get_embeddings() -> Embeddings:
    if settings.MUSE_EMBEDDINGS == "local":
        return LocalEmbeddings()
    if settings.MUSE_EMBEDDINGS == "ollama":
        from langchain_ollama import OllamaEmbeddings

        return OllamaEmbeddings(model=settings.MUSE_OLLAMA_EMBED_MODEL, base_url=settings.MUSE_OLLAMA_URL)
    raise UnknownProvider(f"Unknown MUSE_EMBEDDINGS {settings.MUSE_EMBEDDINGS!r}. Use local or ollama.")


def build_index(notes, *, embeddings: Embeddings | None = None) -> InMemoryVectorStore:
    store = InMemoryVectorStore(embeddings or get_embeddings())
    documents = [
        Document(page_content=chunk, metadata={"note_id": note.id, "title": note.title})
        for note in notes
        for chunk in chunk_text(note.body)
    ]
    if documents:
        store.add_documents(documents)
    return store


def retrieve(store: InMemoryVectorStore, question: str, *, k: int = 3) -> list[Document]:
    return [doc for doc, score in store.similarity_search_with_score(question, k=k) if score >= MIN_SCORE]


def format_context(docs: list[Document]) -> str:
    if not docs:
        return "(no matching notes)"
    return "\n\n".join(f"[{i}] {doc.metadata['title']}: {doc.page_content}" for i, doc in enumerate(docs, start=1))


def citations(docs: list[Document]) -> list[dict]:
    seen: dict[int, dict] = {}
    for doc in docs:
        seen.setdefault(doc.metadata["note_id"], {"note_id": doc.metadata["note_id"], "title": doc.metadata["title"]})
    return list(seen.values())
