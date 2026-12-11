---
title: "Wake Muse up: one interface, any model"
summary: What a language model really does, the words interviewers use for it (tokens, context window, temperature), and one LangChain interface that hides which model is answering.
minutes: 8
---

## Why this matters

Muse will talk to a free open-source model on your laptop today, maybe a hosted model at work next year, and a fake model in every test. If your views call one model's library directly, every switch is a rewrite and every test needs a running model. Real AI teams avoid that from day one by putting the model behind one interface. That is the first file you write.

## The idea

**A large language model (LLM)** is a program trained on a huge amount of text to do one thing: given some text, predict what comes next. It does this one **token** at a time. A token is a chunk of text from the model's fixed vocabulary: often a whole short word, sometimes a piece of a longer one, a space or a punctuation mark. For English, a common rule of thumb is about 4 characters, or three quarters of a word, per token. Tokens matter because everything is measured in them: speed, price on paid APIs, and limits.

The biggest limit is the **context window**: the maximum number of tokens the model can look at in one call, counting both what you send and what it writes back. Anything outside the window does not exist for the model. A model also has **no memory between calls**: each call is a fresh start, and a "conversation" only works because your code sends the earlier messages again. You will build exactly that in the next stage.

When the model picks the next token it has a probability for every token in its vocabulary. **Temperature** controls how it samples from them. At 0 it almost always takes the most likely token, so answers are steady and repeatable. Higher values flatten the probabilities so less likely tokens get picked more often: more varied, more creative, and more likely to wander. For a study assistant that should be accurate, a low value like 0.2 is a good default.

Chat models take a list of **messages**, each with a role:

| Role | LangChain class | Who writes it |
|---|---|---|
| system | `SystemMessage` | You, the developer: who the assistant is and its rules |
| human | `HumanMessage` | The user |
| ai | `AIMessage` | The model's reply |

**LangChain** gives every chat model the same interface, `BaseChatModel`. Whatever the model is, you call `model.invoke(messages)` and get an `AIMessage` back, with the reply text in `.text`. That shared interface is what lets you swap models:

```mermaid
flowchart LR
    V[Muse view] --> G[get_chat_model]
    G -->|MUSE_PROVIDER=fake| F[ScriptedChatModel]
    G -->|MUSE_PROVIDER=ollama| O[ChatOllama]
    O --> S[Ollama server on your laptop]
    S --> M[OpenChat model]
```

- **The real path**: Ollama runs open-source models on your own machine and serves them at `http://localhost:11434`. LangChain's `ChatOllama` (from the `langchain-ollama` package) talks to it. **OpenChat** is an open-source chat model (about 7 billion parameters) you can download for free.
- **The local path**: LangChain ships **fake chat models** for testing. `FakeMessagesListChatModel` replies with a list of messages you give it, in order, then starts again. No network, no download, instant, and the same answer every time, which is exactly what tests need.

One setting, `MUSE_PROVIDER`, picks the path. This is Dependency Inversion from Moodboard: Muse depends on the `BaseChatModel` interface, and one function decides the concrete class.

## See it in code

A boba shop's assistant, on a fake model:

```python
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import HumanMessage, SystemMessage

model = GenericFakeChatModel(messages=iter(["Boba pearls are made from tapioca starch."]))
reply = model.invoke([
    SystemMessage("You are a cheerful boba expert. Answer in one sentence."),
    HumanMessage("What are boba pearls made of?"),
])
print(type(reply).__name__, "->", reply.text)
```

```sh
AIMessage -> Boba pearls are made from tapioca starch.
```

Swap the first line for a real model and nothing else changes:

```python
from langchain_ollama import ChatOllama

model = ChatOllama(model="openchat", base_url="http://localhost:11434", temperature=0.2)
```

Creating a `ChatOllama` does not contact the server. Only `invoke()` does, so building one in a test is safe.

One gap to know about: LangChain's fake models do not implement `bind_tools()` (you will use it to give models tools in stage 3); calling it raises `NotImplementedError`. Muse's fake model adds a three-line `bind_tools` that returns itself, because its script already decides when to "call" a tool.

## Clean code corner

**Keep a registry of builders, not an if-chain.**

```python
# Before: every new provider means editing this function
def get_chat_model(name):
    if name == "fake":
        ...
    elif name == "ollama":
        ...

# After: one dict, one lookup, one clear error
PROVIDERS = {"fake": fake_model, "ollama": ollama_model}

def get_chat_model(provider=None):
    name = provider or settings.MUSE_PROVIDER
    ...  # look name up in PROVIDERS, raise UnknownProvider if missing
```

> [!CLEAN]
> Business code depends on the interface. One small function, driven by a setting, chooses the implementation.

## Interview corner

> [!INTERVIEW]
> "An LLM predicts the next token, one token at a time, within a fixed context window and with no memory between calls. I put the model behind LangChain's chat model interface, so switching providers is a setting and tests run on a fake model."

- What is a token, and why do teams count them?
- What is a context window, and what happens to text that does not fit?
- What does temperature change, and what would you set it to for a factual assistant?

## Remember

- An LLM predicts the next token. Tokens are roughly 4 characters of English each.
- The context window limits input plus output tokens per call. Models remember nothing between calls.
- Temperature 0: steady, repeatable answers. Higher: more varied answers, and more drift.
- Every LangChain chat model has the same `invoke(messages) -> AIMessage` interface.
- `get_chat_model()` chooses fake or Ollama from `MUSE_PROVIDER`. Tests always use the fake.
