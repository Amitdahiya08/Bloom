## What you will build

Conversations Muse remembers. Each conversation and its messages live in the database; every new message is answered with a prompt built from a template, the recent history and the new text.

| Piece | Contract |
|---|---|
| `Conversation` model | `title` (CharField, 120), `created_at` |
| `Message` model | `conversation` (ForeignKey, `related_name="messages"`), `role` (choices `user`, `assistant`), `content` (TextField, `blank=True`), `created_at`; ordered by `id` |
| Setting | `MUSE_HISTORY_LIMIT = 6` |
| `muse/prompts.py` | `CHAT_PROMPT`: a `ChatPromptTemplate` of system message, `MessagesPlaceholder("history")`, `("human", "{input}")` |
| | `build_messages(conversation, text) -> list[BaseMessage]`: system, then the last `MUSE_HISTORY_LIMIT` user/assistant messages oldest first, then `text` |
| `muse/services.py` | `chat(conversation, text, *, model) -> Message`: saves the user message and the assistant reply, returns the reply |
| `POST /api/muse/conversations/` (`muse:conversation-list`) | body `{"title": "..."}`, `201` with at least `id` and `title` |
| `GET /api/muse/conversations/<id>/` (`muse:conversation-detail`) | `id`, `title`, `messages: [{"role", "content", ...}]` |
| `POST /api/muse/conversations/<id>/messages/` (`muse:conversation-messages`) | body `{"content": "..."}` (1 to 4000 characters). `201` with the assistant message (`role`, `content`); `400` blank; `404` unknown conversation |

## Steps

1. **Models.** Add `Conversation` and `Message` to `muse/models.py` (`Message.Role` as `TextChoices`, `Meta.ordering = ["id"]`), make and apply the migration, and register them in the admin (a `TabularInline` of messages inside a conversation reads nicely). The model check goes green.

   ```sh
   uv run python manage.py makemigrations muse
   uv run python manage.py migrate
   ```

2. **The template.** Create `muse/prompts.py`. Move Muse's system prompt there as `SYSTEM_PROMPT`, build `CHAT_PROMPT`, and write `history_messages(conversation)` (newest N user/assistant rows, reversed, turned into `HumanMessage`/`AIMessage`) and `build_messages(conversation, text)`. Add `MUSE_HISTORY_LIMIT = 6` to settings. Try `build_messages(Conversation.objects.create(title="t"), "hi")` in the shell: a system message and a human message.

3. **The service.** In `muse/services.py`, write `chat()`: build the messages first, then save the user message, invoke the model, save and return the assistant message. Point `ask()` at `SYSTEM_PROMPT` from `prompts.py` too, so there is one copy.

4. **The API.** In `muse/serializers.py`, a `MessageSerializer` and a `ConversationSerializer` with nested read-only `messages`. In `muse/views.py`, a `ConversationViewSet` (create, retrieve and list mixins with `GenericViewSet`) with an `@action(detail=True, methods=["post"])` named `messages` that validates `content`, calls `services.chat(..., model=get_chat_model())` and answers 201. Register it on a `DefaultRouter` with `basename="conversation"` and add `*router.urls` to `urlpatterns`.

5. **Chat with memory.** Set `MUSE_FAKE_RESPONSES = ["Hi Mina!", "Your name is Mina."]`, create a conversation at http://127.0.0.1:8000/api/muse/conversations/, POST two messages to `/api/muse/conversations/<id>/messages/`, then GET the conversation: four messages, in order. ♡ Set the setting back to `None` and run your checks.

## Done when

- Conversations and messages are stored, with roles `user` and `assistant`.
- Creating and reading a conversation works over the API.
- Posting a message saves it and the reply, and answers 201 with the reply.
- The model receives the system message, then earlier messages oldest first, then the new one.
- Only the last `MUSE_HISTORY_LIMIT` messages are re-sent.
- Unknown conversations are 404 and blank messages 400.

## Try it

- Open a conversation in the admin and read it like a transcript.
- In the shell, `build_messages(conversation, "next")` on a conversation with ten messages: count what comes back with `MUSE_HISTORY_LIMIT` at 6, then at 2.
- With Ollama running (stage 1's bonus), tell Muse your name, then ask for it. Then set `MUSE_HISTORY_LIMIT = 0` and ask again: real models forget instantly.

## If you get stuck

- **The new message appears twice in the prompt**: you saved it before calling `build_messages`. Build first, then save.
- **History comes out newest first**: `order_by("-id")[:N]` gives the newest N; reverse them before building messages.
- **`KeyError` or "missing variables" from the template**: every `{name}` in the template text needs a value in `invoke({...})`. A literal brace in a prompt must be written `{{`.
- **The URL name `muse:conversation-messages` is missing**: the action must be called `messages`, and the router registered with `basename="conversation"`.
