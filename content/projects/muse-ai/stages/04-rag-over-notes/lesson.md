---
title: "RAG: Muse reads your notes"
summary: Retrieval-augmented generation from first principles. Chunking, embeddings, cosine similarity, a vector store, grounded prompts with citations, and RAG vs fine-tuning.
minutes: 9
---

## Why this matters

Ask a model about *your* notes and it has never seen them. Worse, it may answer anyway, confidently and wrong. That is a **hallucination**: fluent text that is not supported by facts, because the model generates likely-sounding tokens, not checked truths. The standard fix in industry is **RAG, retrieval-augmented generation**: find the passages that matter and put them in the prompt, so the model answers from real text and can cite it. Company "chat with your docs" assistants are built this way, and "explain RAG" is one of the most asked AI interview questions.

## The idea

RAG has two phases:

```mermaid
flowchart LR
    N[Notes] --> C[chunk]
    C --> E[embed]
    E --> V[(vector store)]
    Q[Question] --> QE[embed]
    QE --> S[similarity search]
    V --> S
    S --> P[prompt with numbered chunks]
    P --> L[model answers and cites]
```

**1. Index (once per note).**
- **Chunk**: split each note into pieces of a few dozen words. Why? Retrieval should return the *paragraph* about indexes, not a whole 20-page note, and everything you put in the prompt uses up the context window. Chunks **overlap** a little so a sentence cut at a boundary still appears whole in one of them. Real splitters often count tokens; Muse counts words, the same idea.
- **Embed**: an **embedding** is a list of numbers (a vector) that represents a text, made by an **embedding model**, so that texts about similar things get vectors pointing in similar directions. Real embedding models, like `nomic-embed-text` in Ollama, learn this from huge amounts of text and capture meaning: "car" lands near "vehicle".
- **Store**: a **vector store** keeps each chunk, its vector and its metadata (which note it came from) and can find the vectors closest to a query. LangChain's `InMemoryVectorStore` does this in memory. At scale, teams use a vector database or an extension such as pgvector for PostgreSQL, with an index that finds near neighbours without comparing against every vector.

**2. Query (every question).** Embed the question with the *same* model, ask the store for the top `k` chunks by **cosine similarity**: the cosine of the angle between two vectors, from 1 (same direction, same topic) down to 0 (nothing in common) and, for some models, below 0. Drop chunks below a minimum score: if nothing is relevant, the honest answer is "I do not know". Put the rest in the prompt, numbered `[1]`, `[2]`, and tell the model to answer only from them and cite the numbers. Your API returns the matching notes as **citations**, so the user can check the answer.

**Muse's local embeddings.** The scaffold gave you `muse/embeddings.py`: `LocalEmbeddings` uses the *hashing trick*. Each word is hashed into one of 1,024 buckets and the counts become the vector. It matches shared words, not meanings, but it is free, instant and deterministic, so it is the default and the tests can rely on it. It implements LangChain's `Embeddings` interface (`embed_documents`, `embed_query`), so swapping in `OllamaEmbeddings` is one setting. LangChain also ships `DeterministicFakeEmbedding` (random-looking vectors derived from a hash of the text) for testing plumbing.

**RAG vs fine-tuning.** **Fine-tuning** keeps training a model on your examples, which changes its weights. It is good for teaching a *style* or a *format*, but it is slow, costly, has to be repeated when facts change, and the model still cannot point to a source. **RAG** leaves the model alone and changes the *input*: new notes are searchable the moment they are indexed, answers come with citations, and deleting a document removes the knowledge. For "answer from our documents", start with RAG.

## See it in code

A plant-care store (not your notes), with Muse's local embeddings:

```python
from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore

from muse.embeddings import LocalEmbeddings

store = InMemoryVectorStore(LocalEmbeddings())
store.add_documents([
    Document("Water a snake plant every two to three weeks.", metadata={"plant": "snake plant"}),
    Document("Monstera likes bright indirect light and humid air.", metadata={"plant": "monstera"}),
    Document("Cacti need very little water in winter.", metadata={"plant": "cactus"}),
])
for doc, score in store.similarity_search_with_score("How often should I water my snake plant?", k=2):
    print(round(score, 2), doc.metadata["plant"], "|", doc.page_content)
```

```sh
0.51 snake plant | Water a snake plant every two to three weeks.
0.18 cactus | Cacti need very little water in winter.
```

The cactus line shares only the word "water". A minimum score decides whether such a weak match is worth sending.

Overlapping word windows, the heart of a chunker:

```python
words = text.split()
step = max_words - overlap          # 80 words per chunk, 20 shared: start every 60 words
for start in range(0, len(words), step):
    chunk = " ".join(words[start:start + max_words])
```

## Clean code corner

**Make the expensive dependency optional, not hidden.**

```python
# Before: always builds from the database, so evals and tests cannot pass their own index
def answer_question(question, *, model):
    store = rag.build_index(Note.objects.all())

# After: the default is the database, and callers can inject a store
def answer_question(question, *, model, store=None):
    if store is None:
        store = rag.build_index(Note.objects.all())
```

> [!CLEAN]
> Default to the real thing, allow injection. Your eval command in the last stage depends on that `store=` argument.

## Interview corner

> [!INTERVIEW]
> "RAG grounds the model in our own data: we chunk documents, embed them, retrieve the most similar chunks for each question and put them in the prompt with citations. It reduces hallucinations and updates instantly, unlike fine-tuning."

- Explain how RAG works, step by step.
- What is an embedding, and how do you measure similarity between two?
- When would you choose fine-tuning over RAG?

## Remember

- Hallucination: fluent but unsupported output. RAG grounds answers in retrieved text.
- Index: chunk (with overlap), embed, store vectors with metadata.
- Query: embed the question with the same model, top-k by cosine similarity, drop low scores, prompt with numbered chunks.
- Return citations so users can check the answer.
- RAG changes the input; fine-tuning changes the weights. Facts: RAG. Style and format: fine-tuning.
