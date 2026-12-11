---
title: Tools and your own agent loop
summary: How tool calling really works (the model asks, your code runs), and the agent loop that turns a chat model into an agent, with a step limit.
minutes: 9
---

## Why this matters

"Add graphs to my study list" needs more than words: something has to write a row in your database. A language model cannot do that. It only produces text. **Tool calling** is how AI products act anyway: the model *asks* for a function to be run, and your code decides whether and how to run it. The code that runs that conversation between model and tools is the **agent loop**, the heart of every "AI agent". Today you write it yourself, about 25 lines, so "agents" are never a black box to you again.

## The idea

**Tool calling, step by step.**
1. You describe your tools to the model: a name, a description, and a JSON schema of the arguments. In LangChain, `model.bind_tools(tools)` attaches them to every call.
2. The model reads the user's message and the tool descriptions. If a tool would help, it replies with an `AIMessage` whose `.tool_calls` is a list like `[{"name": "add_study_task", "args": {"title": "Graphs"}, "id": "call_1"}]`, usually with no text.
3. **Your code** runs the function with those arguments. The model never runs anything; it only wrote structured text.
4. You send the result back as a `ToolMessage` with the same `tool_call_id`, so the model knows which request it answers.
5. The model is called again, now seeing the result. It may call more tools, or write the final answer.

**`@tool`** turns a plain Python function into a LangChain tool. The function name becomes the tool's name, the docstring its description, and the type hints its argument schema. Those are what the model reads to decide when and how to call it, so write the docstring for the model: what the tool does and when to use it.

**The agent loop**:

```mermaid
flowchart TD
    A[messages] --> B[call the model with tools bound]
    B --> C{tool calls?}
    C -->|no| D[final answer]
    C -->|yes| E[run each tool]
    E --> F[append ToolMessages]
    F --> G{steps left?}
    G -->|yes| B
    G -->|no| H[stop: max steps]
```

**Agents vs chains.** A **chain** is a fixed sequence your code decides: build prompt, call model, parse. Stage 2 was a chain. An **agent** lets the model decide the next step at run time, which tools, in what order, and when it is done. More flexible, less predictable. That is why every agent needs guard rails in the loop itself:

- **A step limit** (`max_steps`). Models can loop, calling the same tool forever. Each step is a model call that takes time and tokens, so stop after N and return a polite message.
- **Errors go back as data.** An unknown tool name or bad arguments must not crash the request. Return a `ToolMessage` that says what went wrong (with `status="error"`) and let the model recover.
- **A registry.** Look tools up by name in a dict you built. The model can only reach functions you put there, which is also your security boundary.

**Which models can call tools?** Only models trained for it. In Ollama, models such as `llama3.2` and `qwen2.5` support tools; if a model does not, Ollama answers with an error saying so. In tests, the fake model "calls" tools because its script contains `AIMessage`s with `tool_calls`.

## See it in code

A boba-shop tool, called the way your loop will call it:

```python
from langchain_core.tools import tool

MENU = {"taro": 180, "matcha": 220}


@tool
def drink_price(drink: str) -> str:
    """Look up the price of a boba drink in rupees."""
    return f"{drink} costs {MENU[drink]} rupees"


print(drink_price.name, "|", drink_price.description, "|", drink_price.args)
call = {"name": "drink_price", "args": {"drink": "taro"}, "id": "call_1", "type": "tool_call"}
result = drink_price.invoke(call)
print(type(result).__name__, result.tool_call_id, result.content)
```

```sh
drink_price | Look up the price of a boba drink in rupees. | {'drink': {'title': 'Drink', 'type': 'string'}}
ToolMessage call_1 taro costs 180 rupees
```

Invoke a tool with a whole tool call (as it appears in `ai.tool_calls`) and LangChain hands back a ready `ToolMessage` with the right `tool_call_id`. If the arguments do not match the schema, `invoke` raises a validation error: catch it and send it back.

A fake model that asks for a tool, for your own tests:

```python
AIMessage(content="", tool_calls=[{"name": "drink_price", "args": {"drink": "taro"}, "id": "call_1"}])
```

## Clean code corner

**Fail soft at the boundary.** A tool error is information for the model, not a reason to crash the request.

```python
# Before: one bad tool call from the model is a 500 for the user
result = registry[call["name"]].invoke(call)

# After: every outcome becomes a ToolMessage
def run_tool_call(call, registry) -> ToolMessage:
    tool = registry.get(call["name"])
    if tool is None:
        return ToolMessage(f"Error: there is no tool named {call['name']}.", tool_call_id=call["id"], status="error")
    ...  # try: tool.invoke(call), except Exception: an error ToolMessage
```

> [!CLEAN]
> Give the loop one job (drive model and tools) and give tools one job each. Small tools with clear docstrings are easier for models, and for people.

## Interview corner

> [!INTERVIEW]
> "With tool calling the model only emits a structured request, a name and JSON arguments. My agent loop executes it from a registry, feeds the result back as a ToolMessage, and stops after a maximum number of steps."

- Does the model run your function? Walk me through one tool call.
- What is the difference between a chain and an agent?
- What can go wrong in an agent loop, and how do you protect against it?

## Remember

- `@tool`: name, docstring and type hints become what the model reads.
- `model.bind_tools(tools)`; tool requests arrive in `ai.tool_calls` as name, args and id.
- Your code runs the tool and replies with a `ToolMessage` carrying the same `tool_call_id`.
- Agent loop: call model, run tool calls, append results, repeat until a plain answer or `max_steps`.
- Unknown tools and bad arguments become error ToolMessages, never crashes.
