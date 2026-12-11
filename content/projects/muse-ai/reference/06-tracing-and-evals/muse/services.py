"""Muse's business logic. Every function takes the chat model as an argument."""
from __future__ import annotations

from dataclasses import dataclass, field

from django.conf import settings
from langchain_core.language_models import BaseChatModel
from langchain_core.vectorstores import InMemoryVectorStore

from muse import rag
from muse.agent import run_agent
from muse.guardrails import check_input
from muse.models import Conversation, Message, Note
from muse.prompts import RAG_PROMPT, build_messages
from muse.tools import TOOLS


@dataclass
class Answer:
    reply: str
    citations: list[dict] = field(default_factory=list)


def answer_question(question: str, *, model: BaseChatModel, store: InMemoryVectorStore | None = None,
                    callbacks: list | None = None) -> Answer:
    question = check_input(question)
    if store is None:
        store = rag.build_index(Note.objects.all())
    docs = rag.retrieve(store, question)
    messages = RAG_PROMPT.invoke({"context": rag.format_context(docs), "question": question}).to_messages()
    reply = model.invoke(messages, config={"callbacks": callbacks or []})
    return Answer(reply=str(reply.text), citations=rag.citations(docs))


def chat(conversation: Conversation, text: str, *, model: BaseChatModel, callbacks: list | None = None) -> Message:
    text = check_input(text)
    messages = build_messages(conversation, text)  # history first, so the new text is not in it twice
    conversation.messages.create(role=Message.Role.USER, content=text)
    result = run_agent(messages, model=model, tools=TOOLS, max_steps=settings.MUSE_MAX_STEPS, callbacks=callbacks)
    return conversation.messages.create(role=Message.Role.ASSISTANT, content=result.reply, steps=result.steps)
