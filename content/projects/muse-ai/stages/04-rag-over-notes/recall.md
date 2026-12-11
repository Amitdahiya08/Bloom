## Remember

- **Hallucination**: fluent output not supported by facts. RAG reduces it by grounding the prompt in retrieved text.
- **RAG**: index (chunk, embed, store) once; for each question, embed it, retrieve the top `k`, prompt with numbered chunks, cite.
- **Chunks** overlap so sentences cut at a boundary survive whole in one chunk.
- An **embedding** is a vector for a text; similar texts point in similar directions. Use the same embedding model for documents and queries.
- **Cosine similarity** compares directions: near 1 similar, near 0 unrelated. Drop weak matches with a minimum score.
- A **vector store** keeps vectors with metadata and finds nearest neighbours (`InMemoryVectorStore` here; pgvector or a vector database at scale).
- **RAG vs fine-tuning**: RAG changes the input (fresh facts, citations); fine-tuning changes the weights (style, format).

## Interview questions

<details><summary>Explain RAG end to end.</summary>

Offline, we split documents into overlapping chunks, embed each chunk with an embedding model and store the vectors with metadata in a vector store. At question time, we embed the question with the same model, retrieve the k most similar chunks by cosine similarity, drop weak matches, and build a prompt that contains the numbered chunks and instructions to answer only from them and cite. The model's answer is returned together with citations to the source documents.
</details>

<details><summary>What is an embedding?</summary>

A vector, a list of numbers, that an embedding model produces for a piece of text, trained so that texts with similar meaning get vectors that point in similar directions. That turns "find related text" into geometry: we compare vectors with cosine similarity. In Muse the default is a hashing embedding that matches shared words; with Ollama we use nomic-embed-text, which captures meaning.
</details>

<details><summary>RAG or fine-tuning: how do you choose?</summary>

If the problem is knowledge, facts that change or must be cited, I use RAG: documents are searchable as soon as they are indexed, answers can point to sources, and removing a document removes the knowledge. If the problem is behaviour, a tone, a format or a narrow task the base model does poorly, fine-tuning can help. They combine well: a fine-tuned model can still use RAG. Fine-tuning is the bigger investment, so I start with prompting and RAG.
</details>

<details><summary>How do you reduce hallucinations?</summary>

Ground the model with retrieved context and tell it to answer only from that context and to say when it does not know. Drop low-similarity chunks so it is not handed misleading text. Ask for citations so users can verify. Use a low temperature for factual answers. And measure it: evals with known questions check that answers cite the right sources.
</details>

<details><summary>How would this scale to a million documents?</summary>

The in-memory store compares the query with every vector, which is fine for a few thousand chunks. At scale I would persist vectors in a vector database or PostgreSQL with pgvector, use an approximate nearest-neighbour index, embed documents in a background job when they change instead of at request time, and filter by metadata such as the user who owns the notes.
</details>

## Traps

- Embedding documents with one model and questions with another (the vectors are not comparable).
- Sending every retrieved chunk however weak the score.
- Chunks that are too big (unfocused, eat the context window) or too small (lose meaning).
- Forgetting citations: users then cannot tell a grounded answer from a hallucination.
