"""
The model provider layer: the rest of Muse asks for "a chat model" and never
cares which one it gets. One setting, MUSE_PROVIDER, picks the implementation.
"""
from __future__ import annotations

from django.conf import settings
from langchain_core.language_models import BaseChatModel
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage

DEFAULT_FAKE_REPLY = (
    "Hi, I am Muse, running on the local fake model. "
    "Set MUSE_PROVIDER=ollama to talk to a real open-source model."
)


class UnknownProvider(Exception):
    """MUSE_PROVIDER names a provider Muse does not know."""


class ScriptedChatModel(FakeMessagesListChatModel):
    """LangChain's fake chat model: plays its responses in order, then loops.

    LangChain's fake models do not implement bind_tools(), so this one adds it:
    the script already decides when to call a tool, so binding changes nothing.
    """

    def bind_tools(self, tools, **kwargs) -> "ScriptedChatModel":
        return self


def fake_model() -> ScriptedChatModel:
    script = settings.MUSE_FAKE_RESPONSES or [DEFAULT_FAKE_REPLY]
    responses = [AIMessage(content=r) if isinstance(r, str) else r for r in script]
    return ScriptedChatModel(responses=responses)


def ollama_model() -> BaseChatModel:
    from langchain_ollama import ChatOllama  # imported here: only the real path needs it

    return ChatOllama(
        model=settings.MUSE_OLLAMA_MODEL,
        base_url=settings.MUSE_OLLAMA_URL,
        temperature=settings.MUSE_TEMPERATURE,
    )


PROVIDERS = {"fake": fake_model, "ollama": ollama_model}


def get_chat_model(provider: str | None = None) -> BaseChatModel:
    name = provider or settings.MUSE_PROVIDER
    try:
        build = PROVIDERS[name]
    except KeyError:
        raise UnknownProvider(f"Unknown MUSE_PROVIDER {name!r}. Use one of: {', '.join(PROVIDERS)}.") from None
    return build()
