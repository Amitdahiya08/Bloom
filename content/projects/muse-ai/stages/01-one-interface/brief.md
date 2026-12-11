## What you will build

Muse's first endpoint: send a message, get the model's answer. Behind it sits a **provider layer** that hands out a LangChain chat model: a fake one by default and in every test, or a real open-source model through Ollama when you flip a setting. When you started Muse, Bloom installed `langchain-core`, `langchain-ollama` and `numpy` into your studio for you.

| Piece | Contract |
|---|---|
| App | `muse` in `INSTALLED_APPS`; `studio/urls.py` includes `muse.urls` at `api/muse/`; `app_name = "muse"` |
| Settings | `MUSE_PROVIDER` (env var, default `"fake"`), `MUSE_OLLAMA_URL`, `MUSE_OLLAMA_MODEL` (default `"openchat"`), `MUSE_TEMPERATURE` (`0.2`), `MUSE_FAKE_RESPONSES` (`None`) |
| `muse/providers.py` | `ScriptedChatModel`: a `FakeMessagesListChatModel` with `bind_tools(self, tools, **kwargs)` returning `self` |
| | `UnknownProvider` exception; `get_chat_model(provider=None)` returns a `BaseChatModel` |
| `get_chat_model("fake")` | a `ScriptedChatModel` playing `settings.MUSE_FAKE_RESPONSES` in order (strings become `AIMessage`s), or one short greeting when it is `None` |
| `get_chat_model("ollama")` | `ChatOllama(model=MUSE_OLLAMA_MODEL, base_url=MUSE_OLLAMA_URL, temperature=MUSE_TEMPERATURE)` |
| `get_chat_model()` | uses `settings.MUSE_PROVIDER`; any unknown name raises `UnknownProvider` |
| `POST /api/muse/ask/` (`muse:ask`) | body `{"message": "..."}` (1 to 4000 characters). `200` `{"reply": "...", "provider": "fake"}`; `400` `{"error": "..."}` for a missing, blank or too long message |

## Steps

1. **Switch Muse on.** Add `"muse",` to `INSTALLED_APPS` in `studio/settings.py`, and `path("api/muse/", include("muse.urls")),` to `studio/urls.py`. Run your checks: the first one goes green. ✿

2. **Settings.** Add `import os` at the top of `studio/settings.py` (Plant Pal may have added it already), and this block at the bottom:

   ```python
   # Muse: which chat model answers. "fake" (default) is LangChain's fake chat model,
   # offline and free. "ollama" is a real open-source model running on your laptop.
   MUSE_PROVIDER = os.environ.get("MUSE_PROVIDER", "fake")
   MUSE_OLLAMA_URL = os.environ.get("MUSE_OLLAMA_URL", "http://localhost:11434")
   MUSE_OLLAMA_MODEL = os.environ.get("MUSE_OLLAMA_MODEL", "openchat")
   MUSE_TEMPERATURE = 0.2
   # What the fake model says, in order (it loops). None means a short greeting.
   MUSE_FAKE_RESPONSES = None
   ```

3. **The provider layer.** Create `muse/providers.py`. Import `FakeMessagesListChatModel` from `langchain_core.language_models.fake_chat_models` and write `ScriptedChatModel` with its `bind_tools`. Then two small builders, `fake_model()` and `ollama_model()` (import `ChatOllama` from `langchain_ollama` inside it), a `PROVIDERS` dict, and `get_chat_model()`. Try it in `uv run python manage.py shell`:

   ```python
   >>> from muse.providers import get_chat_model
   >>> get_chat_model().invoke("hi").text
   ```

   You should see your greeting. The provider checks go green.

4. **The endpoint.** In `muse/services.py`, write `ask(message, *, model) -> str`: invoke the model with a `SystemMessage` (who Muse is) and a `HumanMessage`, and return `str(reply.text)`. In `muse/views.py`, a DRF `@api_view(["POST"])` view validates the body with a small serializer (`CharField(max_length=4000)`), calls `services.ask(..., model=get_chat_model())` and returns the JSON. Name the path `ask` in `muse/urls.py`.

5. **Talk to Muse.** `uv run python manage.py runserver`, open http://127.0.0.1:8000/api/muse/ask/, and POST `{"message": "Hello Muse"}` in the form at the bottom. Run your checks.

## Done when

- `muse` is installed and `/api/muse/ask/` exists.
- `get_chat_model("fake")` returns a LangChain chat model that plays `MUSE_FAKE_RESPONSES` in order and accepts `bind_tools()`.
- `get_chat_model("ollama")` builds a `ChatOllama` from the settings; an unknown name raises `UnknownProvider`.
- `POST /api/muse/ask/` answers `{"reply", "provider"}` from the configured model, and 400 for a bad message.

## Try it

- In `studio/settings.py` set `MUSE_FAKE_RESPONSES = ["Indexes make reads fast.", "Start with arrays."]` and ask twice: the script plays in order. Set it back to `None`.
- In the shell, `get_chat_model("ollama")` works even with Ollama switched off: creating the model does not touch the network. Only `invoke()` does.
- Read your `PROVIDERS` dict. Adding a hosted model later is one builder and one line.

## If you get stuck

- **`NotImplementedError` from `bind_tools`**: LangChain's fake models do not have it. `ScriptedChatModel` needs its own `bind_tools` that returns `self`.
- **The reply is the greeting, not your script**: the tests change `MUSE_FAKE_RESPONSES` while they run, so read `settings.MUSE_FAKE_RESPONSES` inside `fake_model()`, not once at import time.
- **`ModuleNotFoundError: langchain_core`**: the packages are not in your studio. Run `uv add "langchain-core>=1.9,<2" "langchain-ollama>=1.2,<2" "numpy>=2.1,<3"` in your studio folder.
- **The reply looks like `content='...'`**: return `reply.text` (the text), not the whole `AIMessage`.

## Run it for real (optional)

Bloom checks the fake path only. This is your bonus: Muse on a real open-source model, free, on your laptop.

1. **Install Ollama.** Mac: download the app from ollama.com (or `brew install ollama`) and open it. Windows: download the Windows installer from ollama.com and run it. Either way, Ollama then runs in the background at `http://localhost:11434`.
2. **Download a model** (once). OpenChat is about 4 GB and is comfortable with 8 GB of RAM or more. On a laptop with less memory, take a smaller model like `llama3.2` (3 billion parameters, about 2 GB) or `qwen2.5:3b`.

   ```sh
   ollama pull openchat
   ollama run openchat "Say hi in five words"
   ```

3. **Point Muse at it.** Mac: `MUSE_PROVIDER=ollama uv run python manage.py runserver`. Windows PowerShell: `$env:MUSE_PROVIDER="ollama"` then `uv run python manage.py runserver`. For the small model, also set `MUSE_OLLAMA_MODEL=llama3.2`.

Ollama also speaks the OpenAI API format at `http://localhost:11434/v1`, so any tool built for that format works with it too.
