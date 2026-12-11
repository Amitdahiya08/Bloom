"""
Muse's agent loop (the harness): model -> tool calls -> run them -> feed the
results back -> model again, until the model answers in plain text or we hit
the step limit.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, ToolMessage
from langchain_core.tools import BaseTool

GAVE_UP = "I could not finish that in the steps I am allowed. Try a smaller request."


@dataclass
class AgentResult:
    reply: str
    stopped: str  # "final_answer" or "max_steps"
    steps: list[dict] = field(default_factory=list)


def run_tool_call(call: dict, registry: dict[str, BaseTool], config: dict) -> ToolMessage:
    tool = registry.get(call["name"])
    if tool is None:
        return ToolMessage(f"Error: there is no tool named {call['name']}.", tool_call_id=call["id"], status="error")
    try:
        return tool.invoke(call, config=config)  # a tool call in, a ToolMessage out
    except Exception as exc:  # bad arguments or a failing tool: tell the model, do not crash
        return ToolMessage(f"Error: {exc}", tool_call_id=call["id"], status="error")


def run_agent(messages: list[BaseMessage], *, model: BaseChatModel, tools: list[BaseTool],
              max_steps: int = 5, callbacks: list | None = None) -> AgentResult:
    config = {"callbacks": callbacks or []}
    registry = {tool.name: tool for tool in tools}
    bound = model.bind_tools(tools)
    messages = list(messages)
    steps: list[dict] = []
    for _ in range(max_steps):
        ai = bound.invoke(messages, config=config)
        messages.append(ai)
        if not ai.tool_calls:
            return AgentResult(reply=str(ai.text), stopped="final_answer", steps=steps)
        for call in ai.tool_calls:
            result = run_tool_call(call, registry, config)
            messages.append(result)
            steps.append({"tool": call["name"], "args": call["args"], "output": str(result.content)})
    return AgentResult(reply=GAVE_UP, stopped="max_steps", steps=steps)
