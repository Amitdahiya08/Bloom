---
title: Tracing and evals (the grand finale)
summary: Observability for AI systems (traces from LangChain callbacks, with steps, tokens and latency) and evals (a dataset, scorers and a scorecard you can gate releases on).
minutes: 9
---

## Why this matters

A user says "Muse gave me a weird answer yesterday". Without a record of that run (what went in, which tools ran, which notes were retrieved) you can only guess. And when you change a prompt to fix one answer, how do you know you did not break five others? Normal unit tests cannot judge free text. AI teams answer both questions with two habits: **trace every run** and **evaluate against a dataset**. They are what separate a demo from a product, and interviewers at AI companies ask about them directly.

## The idea

**Tracing.** A **trace** is the record of one request through your system, broken into **steps** (often called spans): each model call, each tool call, with what went in and out, how many tokens, and how long it took. Muse stores one `Trace` row per `/ask/` or chat message: kind, input, output, status (`ok`, `blocked`, `error`), model name, steps, token counts and latency in milliseconds.

How do you see inside a LangChain run without touching the agent loop? **Callbacks.** Every LangChain model and tool reports events to the handlers you pass in `config={"callbacks": [...]}`: `on_chat_model_start` (with the messages), `on_llm_end` (with the reply), `on_tool_end` (with the tool's output), and more. A `BaseCallbackHandler` subclass that records them is a tracer. Hosted tracing products for LLM apps work the same way: a callback handler that ships the events to a dashboard.

**Tokens and cost.** Real models report usage on the reply: `ai.usage_metadata` is `{"input_tokens", "output_tokens", "total_tokens"}`, and `ChatOllama` fills it in. When it is missing (fake models), estimate: about 4 characters per token, rounded up. Muse's local models are free, but on a paid API **cost = input tokens × input price + output tokens × output price** (output tokens usually cost more), which is why traces store tokens: the price can change, the token counts do not. **Latency** is measured around the whole run with `time.perf_counter()`.

Traces hold user text, so redact PII before storing it, the same rule as stage 5. Blocked requests get a trace too: that is how you notice someone probing your guardrails.

**Evals.** An **eval** is a test for behaviour that is not exactly predictable. Three parts:
- a **dataset**: inputs with expectations (`muse/eval_cases.json`, already in your studio);
- **scorers**: functions that check one result against its expectations and explain each miss;
- a **scorecard**: how many cases passed.

Muse's scorers are **deterministic**: was the input blocked? Was the right note cited? Does the reply contain a phrase? They are cheap and exact. For qualities like "is this answer helpful and faithful to the notes?", teams also use **LLM-as-a-judge**: a second model grades the answer against a rubric, and its grades are checked against human ones.

Run evals **offline** before every release, like tests: a prompt change that drops the score below a threshold fails the build (`--min-score` in your command). Then watch **online** signals from traces in production, and add every real failure you find to the dataset, so it can never come back unnoticed.

```mermaid
flowchart LR
    D[eval dataset] --> R[run Muse on each case]
    R --> S[scorers]
    S --> C[scorecard]
    C --> G{score >= min?}
    G -->|yes| P[ship]
    G -->|no| F[fix the prompt or code]
    T[traces from real use] --> D
```

## See it in code

A callback handler on a boba assistant (not Muse):

```python
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage


class PrintHandler(BaseCallbackHandler):
    def on_chat_model_start(self, serialized, messages, **kwargs):
        print("model starts with", len(messages[0]), "message(s)")

    def on_llm_end(self, response, **kwargs):
        message = response.generations[0][0].message
        print("model ended:", message.text, "| usage:", message.usage_metadata)


usage = {"input_tokens": 12, "output_tokens": 5, "total_tokens": 17}
model = GenericFakeChatModel(messages=iter([AIMessage("Taro is sold out.", usage_metadata=usage)]))
model.invoke("Is taro available?", config={"callbacks": [PrintHandler()]})
```

```sh
model starts with 1 message(s)
model ended: Taro is sold out. | usage: {'input_tokens': 12, 'output_tokens': 5, 'total_tokens': 17}
```

`messages` is a list of lists (one per prompt in a batch), so the prompt is `messages[0]`. Every callback also gets a `run_id` keyword: use it to match a start with its end.

## Clean code corner

**A context manager for "always record, even on failure".**

```python
@contextmanager
def traced(kind, text, *, model):
    run = TraceHandler()
    started = time.perf_counter()
    try:
        yield run                    # the view passes callbacks=[run] to the service
    except GuardrailBlocked:
        ...                          # status blocked, then raise again
    finally:
        ...                          # latency, steps, tokens, save
```

`finally` runs on success, on a blocked request and on a crash, so no run is ever missing from your traces.

> [!CLEAN]
> Observability is a cross-cutting concern: wrap the work, do not scatter logging lines through it.

## Interview corner

> [!INTERVIEW]
> "I trace every run with LangChain callbacks, so each request has its steps, tokens and latency, and I gate prompt and model changes on an eval dataset with deterministic scorers, adding every production failure as a new case."

- How do you test an LLM feature when the output is not exactly predictable?
- What would you put in a trace, and what would you keep out?
- How would you estimate and control the cost of an LLM feature?

## Remember

- A trace records one run: input, output, status, steps, tokens, latency. Redact PII first.
- LangChain callbacks (`on_chat_model_start`, `on_llm_end`, `on_tool_end`) are the hook for tracing.
- Prefer `usage_metadata` for tokens; estimate about 4 characters per token when it is missing.
- Evals: dataset, scorers, scorecard. Deterministic scorers first, LLM-as-a-judge for fuzzy qualities.
- Gate releases on the eval score, and turn real failures into new cases.
