## What you will build

Muse answers from your own notes. Notes are chunked, embedded with LangChain's `Embeddings` interface and stored in an `InMemoryVectorStore`; `/api/muse/ask/` retrieves the closest chunks, puts them in the prompt, and returns the answer with citations. `muse/embeddings.py` (`LocalEmbeddings`) is already in your studio from the scaffold: read it, it is 30 lines.

| Piece | Contract |
|---|---|
| `Note` model | `title` (CharField, 200), `body` (TextField), `created_at` |
| `/api/muse/notes/` (`muse:note-list`) | a DRF `ModelViewSet`: `POST` creates (201), `GET` lists |
| Settings | `MUSE_EMBEDDINGS` (env var, default `"local"`), `MUSE_OLLAMA_EMBED_MODEL` (default `"nomic-embed-text"`) |
| `muse/rag.py` | `chunk_text(text, *, max_words=80, overlap=20) -> list[str]`: windows of `max_words` words, each starting `max_words - overlap` words after the last, stopping once a window reaches the end; `[]` for blank text; `ValueError` unless `0 <= overlap < max_words` |
| | `get_embeddings()`: `LocalEmbeddings()` for `"local"`, `OllamaEmbeddings(model=..., base_url=MUSE_OLLAMA_URL)` for `"ollama"` |
| | `build_index(notes, *, embeddings=None) -> InMemoryVectorStore`: one `Document` per chunk with metadata `{"note_id", "title"}`, using `embeddings` or `get_embeddings()` |
| | `retrieve(store, question, *, k=3) -> list[Document]`: the top `k` by similarity, dropping scores below `MIN_SCORE = 0.1` |
| `muse/services.py` | `answer_question(question, *, model, store=None) -> Answer` with `Answer.reply` and `Answer.citations` (`[{"note_id", "title"}]`, one per note, in rank order); builds the index from all notes when `store` is `None`; the prompt contains the chunks numbered `[1]`, `[2]`... |
| `POST /api/muse/ask/` | now answers `{"reply", "citations", "provider"}`; `"citations": []` when nothing matches |

## Steps

1. **Notes.** Add `Note`, make and apply the migration, register it in the admin, and add a `NoteSerializer` and a `NoteViewSet` on the router (`basename="note"`). POST a note at http://127.0.0.1:8000/api/muse/notes/. The first check goes green.

2. **Chunking.** Create `muse/rag.py` and write `chunk_text`. Check it in the shell: `chunk_text(" ".join(str(i) for i in range(200)))` gives 3 chunks starting at 0, 60 and 120.

3. **Index and retrieve.** Add the two settings, then `get_embeddings()`, `build_index()` and `retrieve()` (use `store.similarity_search_with_score(question, k=k)` and keep the documents with `score >= MIN_SCORE`). Then two small helpers: `format_context(docs)` (numbered lines like `[1] SQL indexes: ...`, or `(no matching notes)`) and `citations(docs)` (one dict per note, first appearance wins).

4. **Grounded answers.** In `muse/prompts.py` add `RAG_PROMPT`: a system message that says to answer only from the notes, cite them like `[1]`, and say "I do not know" otherwise, ending with `Notes:\n{context}`, then `("human", "{question}")`. In `muse/services.py`, replace `ask()` with `answer_question()`, and update the ask view to return `citations`.

5. **Ask your notes.** Add two or three real notes from your journey (SQL indexes, idempotency keys, your resume bullets). Ask a question one of them answers: the citations name it. Ask about something you never wrote down: `[]`. ♡ Run your checks.

## Done when

- Notes can be created and listed over the API.
- `chunk_text` makes overlapping word windows that cover the whole text.
- Retrieval puts the most relevant note first and skips unrelated ones.
- `build_index` works with any LangChain `Embeddings`, including `DeterministicFakeEmbedding`.
- `answer_question` puts numbered chunks in the prompt and returns citations.
- `/api/muse/ask/` returns `citations`, empty when no note matches.

## Try it

- Ask the same question with `k=1` and `k=3` in the shell (`retrieve(store, "...", k=1)`) and compare.
- Look at a vector: `LocalEmbeddings().embed_query("database index")`. 1,024 numbers, all zero except two (0.707 each), so its length is 1.
- For real meaning-based search: `ollama pull nomic-embed-text`, then run with `MUSE_EMBEDDINGS=ollama`. Ask "how do I make lookups faster?": a meaning-based model can match the SQL note even though the question never says "index". Your local embeddings cannot.

## If you get stuck

- **`chunk_text` never ends or repeats the last words**: stop the loop once `start + max_words >= len(words)`.
- **`ImportError: numpy`**: the vector store needs numpy for cosine similarity. Run `uv add "numpy>=2.1,<3"` in your studio.
- **Unrelated notes are cited**: you used `similarity_search` without scores. Use `similarity_search_with_score` and keep `score >= MIN_SCORE`.
- **The same note is cited twice**: two of its chunks matched. Build citations from unique `note_id`s.
- **`KeyError: 'context'`**: the template's `{context}` and `{question}` both need values in `RAG_PROMPT.invoke({...})`.
