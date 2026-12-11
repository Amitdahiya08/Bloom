"""Muse's business logic. Every function takes the chat model as an argument."""
from __future__ import annotations

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

SYSTEM_PROMPT = (
    "You are Muse, a warm and precise study and career assistant for a junior "
    "software engineer. Answer clearly and briefly."
)


def ask(message: str, *, model: BaseChatModel) -> str:
    reply = model.invoke([SystemMessage(SYSTEM_PROMPT), HumanMessage(message)])
    return str(reply.text)
