"""
LocalEmbeddings: a small embedding model that runs offline (you use it in the RAG stage).

An embedding model turns text into a vector (a list of numbers) so that texts
about similar things get vectors that point in similar directions. Real models
(nomic-embed-text in Ollama, for example) learn this from huge amounts of text
and understand meaning: "car" lands near "vehicle".

This one uses the "hashing trick" instead: each word is hashed into one of
`size` buckets and the bucket counts become the vector. It matches shared words,
not meaning, but it is fast, free, deterministic and needs no download, which
makes it the right default for local runs and tests. It implements LangChain's
Embeddings interface, so any LangChain vector store can use it, and swapping in
OllamaEmbeddings later changes nothing else.
"""
from __future__ import annotations

import hashlib
import math
import re

from langchain_core.embeddings import Embeddings

WORD = re.compile(r"[a-z0-9]+")
STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "do", "does", "for", "from", "how",
    "i", "in", "is", "it", "my", "of", "on", "or", "so", "that", "the", "this", "to",
    "what", "when", "why", "with", "you", "your",
}


class LocalEmbeddings(Embeddings):
    def __init__(self, size: int = 1024) -> None:
        self.size = size

    def _bucket(self, word: str) -> int:
        # hashlib, not hash(): Python's hash() changes between runs, this never does.
        return int(hashlib.sha256(word.encode("utf-8")).hexdigest(), 16) % self.size

    def _embed(self, text: str) -> list[float]:
        vector = [0.0] * self.size
        for word in WORD.findall(text.lower()):
            if word not in STOP_WORDS:
                vector[self._bucket(word)] += 1.0
        norm = math.sqrt(sum(x * x for x in vector))
        if norm == 0:
            vector[0] = 1e-9  # an all-zero vector has no direction; cosine similarity would divide by 0
            return vector
        return [x / norm for x in vector]  # unit length: only the direction matters

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)
