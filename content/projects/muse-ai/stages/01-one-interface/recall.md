## Remember

- An **LLM** predicts the next **token**, one at a time. In English a token is about 4 characters.
- The **context window** is the most tokens one call can use, input and output together. Text outside it does not exist for the model.
- Models are **stateless**: every call starts fresh, so chat apps re-send history.
- **Temperature**: 0 gives steady, repeatable answers; higher gives variety and more drift. Muse uses 0.2.
- Chat messages have roles: `SystemMessage` (your rules), `HumanMessage` (the user), `AIMessage` (the model).
- Every LangChain chat model shares `invoke(messages) -> AIMessage`, so models are swappable.
- `get_chat_model()` picks fake or Ollama from `MUSE_PROVIDER`; tests always use the fake. That is Dependency Inversion.

## Interview questions

<details><summary>What is a token, and why do teams track token counts?</summary>

A token is a chunk of text from the model's vocabulary: often a short word, sometimes part of a longer word, a space or punctuation. For English, one token is about 4 characters on average. Everything about an LLM call is measured in tokens: how much fits in the context window, how long generation takes (output is produced one token at a time), and on paid APIs, the price. So we count tokens to stay inside the window and to control latency and cost.
</details>

<details><summary>What is a context window?</summary>

The maximum number of tokens a model can take into account in one call, counting the prompt and the answer it writes. Anything that does not fit is simply not seen. That is why chat apps keep only recent history, and why RAG sends only the most relevant chunks of documents instead of everything.
</details>

<details><summary>What does temperature do?</summary>

At each step the model has a probability for every possible next token. Temperature reshapes those probabilities before one is sampled. Near 0, the most likely token almost always wins, so answers are consistent. Higher values make less likely tokens more probable, which gives more varied and creative text, but also more mistakes. For factual assistants and structured output I use a low temperature.
</details>

<details><summary>How would you design an app so you can switch LLM providers easily?</summary>

Depend on an interface, not a vendor. In Muse every part of the code asks a factory, get_chat_model(), for a LangChain chat model, and all chat models share the same invoke interface. A setting chooses the implementation: a local open-source model through Ollama, or a fake model in tests. Adding a provider is one builder function and one entry in a registry, and the business code does not change.
</details>

<details><summary>Why use a fake model in tests instead of the real one?</summary>

A real model needs a running server or network, is slow, and can answer differently each time, so tests would be flaky. A fake model returns scripted answers instantly and identically, so the tests check my code (prompts, tool handling, parsing), which is the part I own. The real model is checked separately, with evals.
</details>

## Traps

- Creating `ChatOllama(...)` inside views: now tests need a running Ollama. Go through `get_chat_model()`.
- Reading `MUSE_FAKE_RESPONSES` once at import time, so changes to the setting are ignored.
- Returning the `AIMessage` object instead of `reply.text`.
- Believing the model "remembers" the last request. It never does; your code sends the history.
