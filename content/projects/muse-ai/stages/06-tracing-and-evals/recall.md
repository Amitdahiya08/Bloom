## Remember

- A **trace** records one run: input (PII redacted), output, status, steps, tokens and latency.
- **LangChain callbacks** (`on_chat_model_start`, `on_llm_end`, `on_tool_end`) are the hook; pass handlers in `config={"callbacks": [...]}` to every `invoke`.
- Token usage comes from `ai.usage_metadata`; estimate about 4 characters per token when it is missing.
- Cost on paid APIs = input tokens × input price + output tokens × output price; store tokens, compute cost.
- Save traces in `finally`, so blocked and failed runs are recorded too.
- **Evals** = dataset + scorers + scorecard. Deterministic scorers first; LLM-as-a-judge for fuzzy qualities.
- Gate changes on the eval score (`--min-score`), and add every production failure as a case.

## Interview questions

<details><summary>How do you test an LLM feature when its output is not exactly predictable?</summary>

Two layers. Unit tests run the code around the model with fake models, so prompts, tool handling, parsing and guardrails are tested exactly and offline. Then evals run the real system on a dataset of representative cases and score properties that must hold, such as "this attack is blocked", "this question cites this document", "the reply mentions this fact". The score is tracked over time and a drop below a threshold blocks the release. For subjective quality I would add an LLM-as-a-judge scorer, validated against human ratings.
</details>

<details><summary>What do you record in a trace, and what do you keep out?</summary>

Per run: the input and output, status, model name, each step (model calls with token counts, tool calls with arguments and results, retrieved document ids), total tokens and latency. That is enough to replay and debug any answer and to watch cost and speed. I keep out secrets and personal data: inputs are redacted before they are stored, and traces have a retention limit.
</details>

<details><summary>How would you estimate and control the cost of an LLM feature?</summary>

Measure tokens per request from traces, input and output separately, and multiply by the provider's prices; output tokens usually cost more. To control it: keep prompts short (a history window, only the top retrieved chunks), cap output length, cap agent steps, cache repeated answers, use a smaller model where quality allows, and alert on token spikes. Running an open-source model locally or on our own servers moves the cost from per-token prices to hardware.
</details>

<details><summary>Offline evals vs online monitoring?</summary>

Offline evals run a fixed dataset before a release, like tests, so we catch regressions from prompt or model changes before users see them. Online monitoring watches real traffic through traces: error and block rates, latency, tokens, user feedback. The two feed each other: failures found online become new offline cases.
</details>

## Traps

- Forgetting to pass callbacks to tools (no tool steps) or to the bound model (no llm steps).
- Saving the trace only on success, so the most interesting runs (blocked, failed) are missing.
- Storing raw user input with PII in traces.
- Treating a 100% eval score as proof: it only covers the cases in the dataset. Keep adding cases.
