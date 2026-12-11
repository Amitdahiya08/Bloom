## What you will build

Muse gets hands: tools to manage your study list, and your own agent loop that lets the model use them safely. Chat messages now go through the agent, and each reply records the tool calls behind it.

| Piece | Contract |
|---|---|
| `StudyTask` model | `title` (CharField, 200), `done` (BooleanField, default `False`), `created_at` |
| `Message.steps` | `JSONField(default=list, blank=True)`: the tool calls behind an assistant reply |
| `muse/tools.py` | `@tool` functions `add_study_task(title: str) -> str` (creates a StudyTask) and `list_study_tasks() -> str` (open tasks, or a line saying the list is empty), each with a docstring; `TOOLS = [add_study_task, list_study_tasks]` |
| `muse/agent.py` | `AgentResult` (dataclass: `reply: str`, `stopped: str`, `steps: list[dict]`) |
| | `run_agent(messages, *, model, tools, max_steps=5) -> AgentResult` |
| `run_agent` behaviour | binds the tools; calls the model at most `max_steps` times; runs each tool call and appends a `ToolMessage` with the call's `tool_call_id`; an unknown tool or a tool that raises gives an error `ToolMessage` whose text contains "Error"; `stopped` is `"final_answer"` or `"max_steps"`; each executed call adds a step `{"tool": name, "args": {...}, "output": "..."}` |
| Setting | `MUSE_MAX_STEPS = 5` |
| `chat()` | runs the agent with `TOOLS` and `MUSE_MAX_STEPS`, saves the reply with its `steps` |
| `POST .../messages/` | the 201 JSON now also has `"steps": [...]` |

## Steps

1. **The model and the tools.** Add `StudyTask` and `Message.steps` to `muse/models.py`, make and apply the migration. Create `muse/tools.py` with the two tools and `TOOLS`. In the shell:

   ```python
   >>> from muse.tools import add_study_task
   >>> add_study_task.invoke({"title": "Graphs"})
   'Added task #1: Graphs'
   ```

   The tool checks go green.

2. **The loop.** Create `muse/agent.py`. Write `run_tool_call(call, registry) -> ToolMessage` first (unknown name or exception: an error ToolMessage, otherwise `tool.invoke(call)`), then `run_agent`: `bound = model.bind_tools(tools)`, a `for` loop over `range(max_steps)`, `ai = bound.invoke(messages)`, append it, return if `not ai.tool_calls`, otherwise run every call, append each result and record a step. After the loop, return a short "could not finish" reply with `stopped="max_steps"`. Copy the list of messages before appending, so you never change the caller's list.

3. **Wire it into chat.** In `services.chat()`, replace `model.invoke(...)` with `run_agent(messages, model=model, tools=TOOLS, max_steps=settings.MUSE_MAX_STEPS)` and save `result.reply` and `result.steps` on the assistant message. Add `steps` to `MessageSerializer`'s fields and `MUSE_MAX_STEPS = 5` to settings.

4. **Watch an agent work.** Script the fake model in `studio/settings.py` (import `AIMessage` from `langchain_core.messages` at the top):

   ```python
   MUSE_FAKE_RESPONSES = [
       AIMessage(content="", tool_calls=[{"name": "add_study_task", "args": {"title": "Graphs"}, "id": "call_1"}]),
       "Graphs are on your study list.",
   ]
   ```

   Post a message to a conversation: the reply has a step, and http://127.0.0.1:8000/admin/ shows the new StudyTask. ✿ Set the setting back to `None` and run your checks.

## Done when

- `TOOLS` holds `add_study_task` and `list_study_tasks`, LangChain tools with descriptions that really work.
- `run_agent` runs the tools the model asks for and returns its final answer, with the steps taken.
- Each tool result goes back to the model as a ToolMessage with the matching `tool_call_id`.
- Unknown tools and bad arguments become error ToolMessages; the loop goes on.
- A model that never stops is stopped after `max_steps` calls, with `stopped="max_steps"`.
- The chat endpoint runs the agent and returns `steps`.

## Try it

- Make the script loop: `MUSE_FAKE_RESPONSES = [AIMessage(content="", tool_calls=[{"name": "list_study_tasks", "args": {}, "id": "c1"}])]`. Post a message: after 5 steps Muse gives up politely instead of spinning forever.
- Ask for a tool that does not exist in the script (`"name": "delete_everything"`) and read the step output.
- With Ollama and a tool-capable model (`ollama pull llama3.2`, `MUSE_OLLAMA_MODEL=llama3.2`), ask "Add binary search to my study list" and watch a real model pick the tool.

## If you get stuck

- **`NotImplementedError: bind_tools`**: your fake model is LangChain's plain one. Use `ScriptedChatModel` from stage 1, which adds `bind_tools`.
- **The model is called once and the tool never runs**: check `ai.tool_calls` (a list), not `ai.content`. A tool-call message usually has empty content.
- **`ValidationError` crashes the request**: that is the tool's argument schema rejecting the model's arguments. Catch exceptions in `run_tool_call` and return an error ToolMessage.
- **The second call does not see the result**: append both the `AIMessage` and each `ToolMessage` to the messages list before calling the model again.
