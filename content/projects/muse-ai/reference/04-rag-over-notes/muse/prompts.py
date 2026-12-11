"""Muse's prompt templates and its short-term memory."""
from __future__ import annotations

from django.conf import settings
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from muse.models import Conversation, Message

SYSTEM_PROMPT = (
    "You are Muse, a warm and precise study and career assistant for a junior "
    "software engineer. Answer clearly and briefly."
)

CHAT_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", SYSTEM_PROMPT),
        MessagesPlaceholder("history"),
        ("human", "{input}"),
    ]
)


def history_messages(conversation: Conversation) -> list[BaseMessage]:
    """The last MUSE_HISTORY_LIMIT user/assistant messages, oldest first."""
    rows = conversation.messages.filter(role__in=[Message.Role.USER, Message.Role.ASSISTANT])
    latest = list(rows.order_by("-id")[: settings.MUSE_HISTORY_LIMIT])
    as_message = {Message.Role.USER: HumanMessage, Message.Role.ASSISTANT: AIMessage}
    return [as_message[row.role](row.content) for row in reversed(latest)]


def build_messages(conversation: Conversation, text: str) -> list[BaseMessage]:
    return CHAT_PROMPT.invoke({"history": history_messages(conversation), "input": text}).to_messages()


RAG_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            SYSTEM_PROMPT + "\n\nAnswer using only the notes below and cite them like [1]. "
            "If the notes do not contain the answer, say you do not know.\n\nNotes:\n{context}",
        ),
        ("human", "{question}"),
    ]
)
