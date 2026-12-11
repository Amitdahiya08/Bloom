"""
Tracing: record every run of Muse (each model call and tool call, tokens and
latency) as a Trace row. LangChain reports what happens through callbacks;
TraceHandler listens to them.
"""
from __future__ import annotations

import math
import time
from contextlib import contextmanager

from langchain_core.callbacks import BaseCallbackHandler

from muse.guardrails import GuardrailBlocked, redact_pii
from muse.models import Trace


def estimate_tokens(text: str) -> int:
    """About 4 characters per token in English, used when a model does not report usage."""
    return math.ceil(len(text) / 4)


class TraceHandler(BaseCallbackHandler):
    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.input_tokens = 0
        self.output_tokens = 0
        self.output = ""
        self.trace: Trace | None = None
        self._prompt_tokens: dict = {}

    def on_chat_model_start(self, serialized, messages, *, run_id, **kwargs) -> None:
        self._prompt_tokens[run_id] = sum(estimate_tokens(m.text) for m in messages[0])

    def on_llm_end(self, response, *, run_id, **kwargs) -> None:
        message = response.generations[0][0].message
        usage = message.usage_metadata or {}
        tokens_in = usage.get("input_tokens", self._prompt_tokens.get(run_id, 0))
        tokens_out = usage.get("output_tokens", estimate_tokens(message.text))
        self.input_tokens += tokens_in
        self.output_tokens += tokens_out
        self.steps.append({"type": "llm", "input_tokens": tokens_in, "output_tokens": tokens_out})

    def on_tool_end(self, output, **kwargs) -> None:
        self.steps.append({"type": "tool", "name": output.name, "output": str(output.content)})  # output is a ToolMessage


@contextmanager
def traced(kind: str, text: str, *, model):
    """with traced("ask", text, model=model) as run: ... pass callbacks=[run], set run.output."""
    run = TraceHandler()
    name = getattr(model, "model", None) or type(model).__name__  # ChatOllama has .model
    trace = Trace(kind=kind, input=redact_pii(text), model_name=name)  # traces never store PII
    started = time.perf_counter()
    try:
        yield run
    except GuardrailBlocked:
        trace.status = Trace.Status.BLOCKED
        raise
    except Exception:
        trace.status = Trace.Status.ERROR
        raise
    finally:
        trace.latency_ms = int((time.perf_counter() - started) * 1000)
        trace.output, trace.steps = run.output, run.steps
        trace.input_tokens, trace.output_tokens = run.input_tokens, run.output_tokens
        trace.save()
        run.trace = trace
