"""Muse's business logic. Every function takes the chat model as an argument."""
from __future__ import annotations

from django.conf import settings
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from muse.agent import run_agent
from muse.models import Conversation, Message
from muse.prompts import SYSTEM_PROMPT, build_messages
from muse.tools import TOOLS


def ask(message: str, *, model: BaseChatModel) -> str:
    reply = model.invoke([SystemMessage(SYSTEM_PROMPT), HumanMessage(message)])
    return str(reply.text)


def chat(conversation: Conversation, text: str, *, model: BaseChatModel) -> Message:
    messages = build_messages(conversation, text)  # history first, so the new text is not in it twice
    conversation.messages.create(role=Message.Role.USER, content=text)
    result = run_agent(messages, model=model, tools=TOOLS, max_steps=settings.MUSE_MAX_STEPS)
    return conversation.messages.create(role=Message.Role.ASSISTANT, content=result.reply, steps=result.steps)
