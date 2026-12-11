## Remember

- LLMs are stateless; **memory** means storing messages and re-sending recent ones.
- Prompt order: system message, history oldest first, then the new human message.
- `ChatPromptTemplate.from_messages([("system", ...), MessagesPlaceholder("history"), ("human", "{input}")])`.
- `template.invoke({...}).to_messages()` gives the list of messages a chat model takes.
- A **sliding window** (`MUSE_HISTORY_LIMIT`) keeps prompts inside the context window. Summaries and retrieval are the next steps up.
- Build the prompt before saving the new message, or it appears twice.
- Prompts belong in one module, as templates, reviewed like code.

## Interview questions

<details><summary>How does a chatbot remember earlier messages if the model is stateless?</summary>

The application stores the conversation, in our case as Message rows in the database, and on every new message it builds a prompt that includes the system instructions, the recent history and the new message. The model sees the history as part of its input each time. Nothing is remembered inside the model.
</details>

<details><summary>The conversation grows past the context window. What are your options?</summary>

First, a sliding window: send only the last N messages, which is simple and predictable. Second, summarisation: periodically ask the model to condense older messages into a short summary that replaces them in the prompt. Third, long-term memory with retrieval: store facts or old messages as embeddings and pull back only the ones relevant to the current question. Most products combine a window with one of the others. I would also count tokens rather than messages when precision matters.
</details>

<details><summary>What is a prompt template and why use one?</summary>

A prompt template defines the structure of a prompt once, with placeholders for the data that changes, like the user's message or the history. LangChain's ChatPromptTemplate produces a list of chat messages from it. It keeps prompts in one place, makes them reviewable and testable like code, and stops string building from spreading across views.
</details>

<details><summary>Why store conversations in your own database rather than relying on the model provider?</summary>

The conversation is product data: the UI needs to show it, support needs to read it, and engineers need it to debug or evaluate bad answers. Keeping it in our database also keeps us provider-independent: switching models does not lose anyone's history.
</details>

## Traps

- Saving the new message before building the prompt (it is sent twice).
- Taking the oldest N messages instead of the newest N.
- Sending unlimited history: slow calls today, context-window errors tomorrow.
- Putting literal `{` `}` in template text without doubling them.
