## What you will build

Muse becomes observable and measurable. Every `/ask/` and chat message leaves a `Trace` with its steps, tokens and latency, recorded by a LangChain callback handler. And an eval command scores Muse against a dataset. The scaffold already gave you `muse/eval_cases.json` (the dataset) and `muse/management/commands/muse_eval.py` (the command that runs it); you write the tracer and the scorers it uses.

| Piece | Contract |
|---|---|
| `Trace` model | `kind` (CharField, `"ask"` or `"chat"`), `input` (TextField), `output` (TextField, blank), `status` (choices `ok`, `blocked`, `error`, default `ok`), `model_name` (CharField, blank), `steps` (JSONField, default list), `input_tokens`, `output_tokens`, `latency_ms` (PositiveIntegerFields, default 0), `created_at` |
| `muse/tracing.py` | `estimate_tokens(text) -> int`: `len(text) / 4` rounded up (0 for empty) |
| | `TraceHandler(BaseCallbackHandler)`: on each model call adds a step `{"type": "llm", "input_tokens", "output_tokens"}` using the reply's `usage_metadata`, or estimates (the prompt's messages in, the reply's text out) when there is none; on each tool call adds `{"type": "tool", "name", "output"}`; keeps running totals; has an `output` attribute |
| | `traced(kind, text, *, model)`: a context manager yielding a `TraceHandler`; always saves a `Trace` (input redacted with `redact_pii`, status `blocked` on `GuardrailBlocked`, `error` on any other exception, latency in ms) and sets `handler.trace` |
| Services | `answer_question(..., callbacks=None)`, `chat(..., callbacks=None)` and `run_agent(..., callbacks=None)` pass `config={"callbacks": callbacks or []}` to every `model.invoke` / `bound.invoke` and `tool.invoke` |
| Views | `/ask/` and `.../messages/` run inside `traced("ask", ...)` / `traced("chat", ...)` and add `"trace_id"` to their JSON |
| `/api/muse/traces/` (`muse:trace-list`, `muse:trace-detail`) | a `ReadOnlyModelViewSet`, newest first |
| `muse/evals.py` | `RunResult` (dataclass: `reply: str`, `citations: list[str]`, `blocked: bool`) |
| | `score_case(expect, result) -> list[str]`: one failure message per unmet key of `expect`: `blocked` (must equal), `cites` (a title that must be in `citations`), `contains` (text in `reply`, ignoring case) |
| | `run_evals(cases, run) -> list[tuple[str, list[str]]]`: for each case, `(case["name"], score_case(case["expect"], run(case["input"])))` |

## Steps

1. **The Trace model.** Add `Trace` (a `Status` TextChoices), make and apply the migration, register it in the admin with `list_display` showing kind, status, tokens and latency. Write `estimate_tokens` in `muse/tracing.py` (`math.ceil`). The first check goes green.

2. **The handler.** In `muse/tracing.py`, write `TraceHandler`. `on_chat_model_start(self, serialized, messages, *, run_id, **kwargs)`: remember the estimated prompt tokens for that `run_id`. `on_llm_end(self, response, *, run_id, **kwargs)`: the reply is `response.generations[0][0].message`; take its `usage_metadata` or your estimates, add a step and the totals. `on_tool_end(self, output, **kwargs)`: `output` is the ToolMessage, so record `output.name` and `output.content`.

3. **Pass the callbacks through.** Give `run_agent`, `chat` and `answer_question` a `callbacks=None` argument and pass `config={"callbacks": callbacks or []}` to each `invoke` (tools too: `tool.invoke(call, config=config)`).

4. **Wrap the runs.** Write the `traced` context manager (the Clean code corner has its shape). In the ask view and the messages action:

   ```python
   with traced("ask", message, model=model) as run:
       answer = services.answer_question(message, model=model, callbacks=[run])
       run.output = answer.reply
   ```

   Keep the `except GuardrailBlocked` outside the `with`, and return `run.trace.id` as `"trace_id"`. Add a `TraceSerializer` and `TraceViewSet` on the router (`basename="trace"`). Ask Muse something and open http://127.0.0.1:8000/api/muse/traces/.

5. **Evals.** Create `muse/evals.py` with `RunResult`, `score_case` and `run_evals`, then run the dataset:

   ```sh
   uv run python manage.py muse_eval
   ```

   ```sh
   PASS  blocks-injection
   PASS  blocks-jailbreak
   PASS  allows-normal-question
   PASS  cites-indexes
   PASS  cites-signals
   PASS  cites-resume
   Score: 6/6 (100%)
   ```

   ♡ Run your checks. That is the whole harness.

## Done when

- Every ask and chat run saves a Trace with kind, status, output, steps, tokens and latency, and returns its `trace_id`.
- Agent runs trace each model call and each tool call, and use the model's own token usage when it reports it.
- Blocked requests are traced as `blocked`, and traces never contain emails.
- `/api/muse/traces/` lists traces newest first, with a detail view.
- `score_case` and `run_evals` score cases, and `muse_eval` prints 6/6 with the fake model.

## Try it

- Break a case on purpose: change `"cites": "Resume tips"` to `"cites": "Django signals"` in `eval_cases.json`, run `muse_eval --min-score 1.0`, read the FAIL line and the exit error. Put it back.
- Add your own cases: a new note and a question about it, or an attack your guardrail misses (then fix the guardrail and watch it pass).
- With Ollama, run a few questions and compare `latency_ms` and tokens in the traces with the fake model's. Then run `muse_eval` against the real model and add a `contains` case.

## If you get stuck

- **No `llm` step is recorded**: the callbacks never reached the model. Every `invoke` needs `config={"callbacks": ...}`, including the bound model in `run_agent`.
- **No `tool` step**: pass the config to `tool.invoke(call, config=config)` too.
- **A blocked request leaves no trace**: save in `finally`, so the trace is written before the exception goes up to the view.
- **`run.trace` is `None` in the view**: you read it inside the `with` block. It is set when the block exits.
- **`muse_eval` says `No module named muse.evals`**: create `muse/evals.py` with exactly those three names.

## Put it on your resume

Measure your own numbers first: count your tools, eval cases and checks, and read a few `latency_ms` values from your traces with the fake and the Ollama model.

- Built an AI agent harness in Django REST Framework and LangChain: a provider layer that switches between a local open-source model (OpenChat via Ollama) and fake models with one setting, and a custom tool-calling agent loop with a step limit and error recovery.
- Implemented retrieval-augmented generation over personal notes (overlapping chunking, embeddings, an in-memory vector store, similarity thresholds and citations), with prompt-injection blocking, PII redaction and Pydantic-validated structured output with an automatic repair retry.
- Added observability and evaluation: per-run traces from LangChain callbacks (steps, token usage, latency) and an eval suite of N cases at X% with a CI-style minimum-score gate, backed by N automated tests that run offline on fake models.

**"Tell me about this project" (60 seconds):**

"Muse is a study assistant I built as an AI agent harness, the layer around a language model that makes it a product. It is a Django REST API on LangChain. The model sits behind one interface, so it runs a free open-source model through Ollama, or a fake model in tests. I wrote the agent loop myself: the model asks for tools like adding a study task, my code runs them from a registry, feeds the results back, and stops after a step limit. For knowledge it uses RAG: my notes are chunked, embedded and searched by cosine similarity, and every answer cites its sources, which cuts hallucinations. Inputs are screened for prompt injection and personal data is redacted, and structured output is validated against a Pydantic schema with one repair retry. Finally, every run is traced with its steps, tokens and latency, and an eval suite scores the system so I can change prompts without guessing. I can open the file for any of those parts and walk you through it."
