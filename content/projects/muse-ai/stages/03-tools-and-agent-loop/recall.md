## Remember

- **Tool calling**: the model returns a structured request (`name`, `args`, `id`); your code runs it.
- `@tool` turns a function into a tool; its name, docstring and type hints are what the model sees.
- `model.bind_tools(tools)` sends the tool schemas with every call.
- The result goes back as a `ToolMessage` with the same `tool_call_id`, then the model is called again.
- The **agent loop**: model, tools, results, repeat until a plain answer or `max_steps`.
- **Chain**: your code fixes the steps. **Agent**: the model picks the next step at run time.
- Unknown tools and bad arguments become error ToolMessages. The registry is your security boundary.
- Only tool-trained models can call tools (in Ollama, for example `llama3.2` or `qwen2.5`).

## Interview questions

<details><summary>Walk me through one tool call, end to end.</summary>

We bind the tools to the model, which sends their names, descriptions and argument schemas with the request. The model replies with an AIMessage whose tool_calls list holds a tool name, JSON arguments and an id. Our agent loop looks the name up in a registry, validates and runs the function, and appends a ToolMessage with the output and the same tool_call_id. Then it calls the model again with the whole history, and the model either calls another tool or writes the final answer using the result. The model never executes code itself.
</details>

<details><summary>What is the difference between a chain and an agent?</summary>

A chain is a fixed pipeline: the code decides every step, for example build the prompt, call the model, parse the output. An agent puts the model in control of the next step: it chooses which tools to call, in what order, and when it is finished. Agents handle open-ended tasks better, but they are less predictable, so they need limits like a maximum number of steps, careful tool design and good tracing.
</details>

<details><summary>What can go wrong in an agent loop, and how do you guard against it?</summary>

The model can loop forever, so I cap the number of model calls. It can request tools that do not exist or pass invalid arguments, so the loop returns an error ToolMessage instead of crashing and the model can correct itself. It can do something harmful, so tools only come from a registry I control, each does one narrow thing, and anything destructive needs confirmation. And it is hard to debug, so every step is recorded, which is what tracing adds later.
</details>

<details><summary>How do you write a good tool for a model?</summary>

One clear job per tool, a precise name, a docstring that says what it does and when to use it, simple typed arguments, and a short, readable text result, including readable errors. The model chooses tools only from their descriptions, so a vague docstring leads to wrong or missing calls.
</details>

## Traps

- Checking `ai.content` for tool calls instead of `ai.tool_calls`.
- Forgetting to append the AIMessage itself before the ToolMessages (the model loses track of what it asked).
- No step limit: one confused model call becomes an endless loop.
- Letting a tool exception become a 500 instead of feedback for the model.
