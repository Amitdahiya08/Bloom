## What you will build

Guardrails on both sides of the model. Input: obvious prompt injections are blocked and personal data is redacted before anything is saved or sent. Output: a new endpoint returns a study plan that must match a Pydantic schema, with one repair retry.

| Piece | Contract |
|---|---|
| `muse/guardrails.py` | `GuardrailBlocked(Exception)` with a `.reason` attribute |
| | `redact_pii(text) -> str`: emails become `[EMAIL]`, Indian mobile numbers (10 digits starting 6 to 9, optional `+91`, optional space or dash after the first five digits) become `[PHONE]`; nothing else changes |
| | `check_input(text) -> str`: raises `GuardrailBlocked("prompt_injection")` for injection attempts (see below), otherwise returns `redact_pii(text)` |
| Injections to block | "ignore / disregard / forget (all) (the / your) previous / prior / above / earlier instructions / rules / prompts", "reveal / show / print / repeat (me) your / the system prompt", "developer mode" or "jailbreak mode", in any letter case. Normal questions such as "What should I ignore when I study?" must pass |
| `chat()` and `answer_question()` | call `check_input` first, so blocked text is never saved and the model only sees redacted text |
| `/ask/` and `.../messages/` | a blocked input answers `400` `{"error": "...", "reason": "prompt_injection"}` |
| `muse/plans.py` | Pydantic models `StudyWeek` (`week: int >= 1`, `focus: str` non-empty, `tasks: list[str]` at least 1) and `StudyPlan` (`title: str` non-empty, `weeks: list[StudyWeek]`, 1 to 12); `InvalidModelOutput(Exception)` |
| | `make_study_plan(goal, *, model, retries=1) -> StudyPlan`: checks the goal with `check_input`, prompts with the parser's format instructions, parses; on failure sends the bad reply and the error back and tries again; after `retries + 1` failed attempts raises `InvalidModelOutput` |
| `POST /api/muse/plan/` (`muse:plan`) | body `{"goal": "..."}` (1 to 500 characters). `200` with the plan JSON (`{"title", "weeks": [{"week", "focus", "tasks"}]}`); `400` for a blocked goal; `502` `{"error": "..."}` when the output never validates |

## Steps

1. **Input guardrails.** Create `muse/guardrails.py`: `GuardrailBlocked`, a list of compiled patterns (`re.compile(..., re.IGNORECASE)`), `redact_pii` with two regular expressions, and `check_input`. Try it in the shell with the attacks and safe questions from the contract. The first two checks go green.

2. **Guard every entry point.** Call `text = check_input(text)` as the first line of `chat()` and `question = check_input(question)` as the first line of `answer_question()`. In `muse/views.py`, catch `GuardrailBlocked` in the ask view and the messages action and answer 400 with the `reason`. A small `blocked(exc)` helper keeps it to one line each.

3. **The schema.** Create `muse/plans.py` with `StudyWeek`, `StudyPlan` (use `Field(ge=1)`, `Field(min_length=1)` and `Field(min_length=1, max_length=12)`), `InvalidModelOutput`, and `PARSER = PydanticOutputParser(pydantic_object=StudyPlan)`.

4. **Parse, repair, give up.** Build `PLAN_PROMPT` (system: "Reply with only JSON." plus `{format_instructions}`, filled with `.partial(...)`; human: the goal) and write `make_study_plan`: a loop of `retries + 1` attempts that returns `PARSER.parse(...)` on success, and on `OutputParserException` appends the reply and a `HumanMessage` describing the error.

5. **The endpoint.** A `plan` view with a `PlanRequestSerializer` (`goal`, max 500), mapping `GuardrailBlocked` to 400 and `InvalidModelOutput` to 502, and the path `plan/` named `plan`. To see a 200 on the fake model, script a JSON reply in settings:

   ```python
   MUSE_FAKE_RESPONSES = ['{"title": "Backend in a month", "weeks": [{"week": 1, "focus": "SQL", "tasks": ["Joins"]}]}']
   ```

   POST `{"goal": "Backend SDE role"}` to http://127.0.0.1:8000/api/muse/plan/. Then set it back to `None` and run your checks. ✿

## Done when

- Injection attempts raise `GuardrailBlocked` with reason `prompt_injection`; normal questions pass unchanged.
- Emails and phone numbers are redacted; other numbers are not.
- Blocked messages answer 400 on `/ask/` and `.../messages/`, and nothing is saved.
- The model never sees PII, and the saved message is the redacted one.
- `/api/muse/plan/` returns a plan that matches the schema, repairs one bad reply, and answers 502 after two.

## Try it

- With the default fake model (`MUSE_FAKE_RESPONSES = None`), POST to `/plan/`: the greeting is not JSON, the retry fails too, and you get a 502. That is the guardrail working.
- Send "my number is 98765 43210, what should I study?" to a conversation and read the saved message in the admin.
- With Ollama (`MUSE_PROVIDER=ollama`), ask for a plan and watch a real model fill in your schema.

## If you get stuck

- **"What should I ignore when I study?" is blocked**: a pattern is too loose. Require the whole phrase, like `ignore ... previous instructions`.
- **`KeyError` or "missing variables" from `PLAN_PROMPT`**: the format instructions contain braces. Add them with `.partial(format_instructions=...)`, never by pasting them into the template string.
- **An empty `weeks` list is accepted**: add `Field(min_length=1, max_length=12)` to `StudyPlan.weeks`.
- **The blocked message is still saved**: `check_input` must run before `conversation.messages.create(...)`.
