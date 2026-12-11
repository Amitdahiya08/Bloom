---
title: Conversations with memory
summary: Prompt templates with ChatPromptTemplate, and short-term memory built from messages stored in the database and trimmed to fit the context window.
minutes: 8
---

## Why this matters

Ask Muse "My name is Mina", then "What is my name?", and right now it has no idea. You learned why: models remember nothing between calls. Every chat product you have used, from support bots to coding assistants, solves this the same way: store the conversation, and send the useful part of it back with every new message. That "useful part" is a design decision interviewers love to probe, because it trades memory against the context window.

## The idea

**Memory is re-sending.** For each new message Muse builds the full prompt again:

```mermaid
sequenceDiagram
    participant U as Mina
    participant M as Muse
    participant DB as Database
    participant L as Model
    U->>M: What is my name?
    M->>DB: last 6 messages of this conversation
    M->>L: system + history + new message
    L-->>M: You told me it is Mina.
    M->>DB: save both messages
    M-->>U: reply
```

Three parts, in this order:
1. **The system message**: who Muse is and how it behaves. Same every time.
2. **The history**: earlier user and assistant messages from the database, oldest first.
3. **The new human message**.

**Prompt templates.** Building that list by hand in every function gets messy fast. LangChain's `ChatPromptTemplate` describes the shape once: a list of `(role, text)` pairs, where text can contain `{variables}`, plus a `MessagesPlaceholder("history")` that is replaced by a whole list of messages. Calling `template.invoke({...})` fills it in, and `.to_messages()` gives the list your model takes. A template is to prompts what a Django template is to HTML: the structure lives in one place, the data comes in at the last moment. Teams review and improve prompts like code, so keeping them in one module (`muse/prompts.py`) matters.

One detail: in template text, `{` and `}` mark variables. If your system prompt needs a literal brace (say, a JSON example), write it doubled, `{{` and `}}`. Values you pass in, like the user's message, are never parsed, so users can type braces freely.

**How much history?** All of it would be simplest, but the context window is finite, every token costs time, and long prompts dilute the model's attention. The common first design is a **sliding window**: keep only the last N messages. Muse uses `MUSE_HISTORY_LIMIT = 6` (three exchanges). Bigger systems add **summarisation** (the model condenses old messages into a short summary that is sent instead) or **long-term memory** (facts stored and retrieved on demand, which is RAG, coming in stage 4). Name all three in an interview; build the window today.

**Why store it in your database?** The conversation is your product's data. It survives restarts, you can show it in the UI, read it in the admin, and later replay it to debug a bad answer.

## See it in code

A plant-care helper (not Muse):

```python
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

PLANT_PROMPT = ChatPromptTemplate.from_messages([
    ("system", "You are Fern, a plant-care helper for {owner}."),
    MessagesPlaceholder("history"),
    ("human", "{input}"),
])
print(PLANT_PROMPT.input_variables)
history = [HumanMessage("My monstera has yellow leaves."), AIMessage("Water it less often.")]
for m in PLANT_PROMPT.invoke({"owner": "Mina", "history": history, "input": "How often exactly?"}).to_messages():
    print(f"{type(m).__name__:14} {m.text}")
```

```sh
['history', 'input', 'owner']
SystemMessage  You are Fern, a plant-care helper for Mina.
HumanMessage   My monstera has yellow leaves.
AIMessage      Water it less often.
HumanMessage   How often exactly?
```

The sliding window is one ORM query you already know: take the newest N rows, then put them back in time order.

```python
latest = list(entry.comments.order_by("-id")[:6])   # newest 6
oldest_first = list(reversed(latest))
```

## Clean code corner

**Read history before you save the new message.** Order of operations is logic too.

```python
# Before: the new message is saved first, so it appears twice in the prompt
conversation.messages.create(role="user", content=text)
messages = build_messages(conversation, text)

# After: build the prompt from the past, then record the present
messages = build_messages(conversation, text)
conversation.messages.create(role="user", content=text)
```

> [!CLEAN]
> Put prompts in one module, as templates. Prompts are code: review them, name them, keep them out of views.

## Interview corner

> [!INTERVIEW]
> "LLMs are stateless, so memory means re-sending history. I store messages in the database and send a sliding window of recent ones through a prompt template; for long conversations I would add summarisation or retrieval-based long-term memory."

- How does a chatbot "remember" earlier messages?
- The conversation gets longer than the context window. What do you do?
- Why keep prompts in templates instead of building strings in views?

## Remember

- Memory = storing messages and re-sending recent ones on every call.
- Prompt = system message + history (oldest first) + new human message.
- `ChatPromptTemplate.from_messages([...])` with `MessagesPlaceholder("history")`; `.invoke({...}).to_messages()`.
- A sliding window (`MUSE_HISTORY_LIMIT`) keeps the prompt inside the context window.
- Literal braces in template text are written `{{` and `}}`.
