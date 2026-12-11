"""Stage 2: Conversations with memory, built from a prompt template."""
from django.test import override_settings

from bloom_test import BloomTestCase


def recording_model(*replies):
    """A fake chat model written by the test: it plays `replies` and remembers every prompt it was sent."""
    from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
    from langchain_core.messages import AIMessage

    class RecordingModel(FakeMessagesListChatModel):
        seen: list = []

        def bind_tools(self, tools, **kwargs):
            return self

        def _generate(self, messages, stop=None, run_manager=None, **kwargs):
            self.seen.append(list(messages))
            return super()._generate(messages, stop, run_manager, **kwargs)

    return RecordingModel(responses=[r if isinstance(r, AIMessage) else AIMessage(r) for r in replies], seen=[])


class MemoryTests(BloomTestCase):
    def setUp(self):
        self.Conversation = self.model("muse", "Conversation")
        self.Message = self.model("muse", "Message")

    def kinds(self, messages):
        return [(type(m).__name__, m.text) for m in messages]

    def test_01_models(self):
        """Conversation has a title, and Message has conversation, role and content"""
        self.require_fields(self.Conversation, "title", "created_at")
        self.require_fields(self.Message, "conversation", "role", "content", "created_at")
        roles = {str(v) for v, _ in (self.Message._meta.get_field("role").choices or [])}
        self.assertTrue({"user", "assistant"} <= roles,
                        f"Message.role should have the choices user and assistant, got {sorted(roles)}.")
        related = self.Message._meta.get_field("conversation").remote_field.related_name
        self.assertEqual(related, "messages", 'Give Message.conversation related_name="messages".')

    def test_02_create_and_read_a_conversation(self):
        """POST /api/muse/conversations/ answers 201, and GET /api/muse/conversations/<id>/ shows its messages"""
        response = self.client.post(self.url("muse:conversation-list"), {"title": "Interview prep"},
                                    content_type="application/json")
        self.assert_status(response, 201, "POST /api/muse/conversations/")
        conversation_id = self.json_body(response).get("id")
        self.assertIsNotNone(conversation_id, 'The 201 answer should include the new conversation\'s "id".')
        detail = self.json_body(self.client.get(self.url("muse:conversation-detail", conversation_id)))
        self.assertEqual(detail.get("title"), "Interview prep", "The detail should show the title.")
        self.assertEqual(detail.get("messages"), [], 'A new conversation should have "messages": [].')

    def test_03_send_a_message(self):
        """POST .../conversations/<id>/messages/ answers 201 with the reply and saves both messages"""
        conversation = self.Conversation.objects.create(title="Prep")
        with override_settings(MUSE_PROVIDER="fake", MUSE_FAKE_RESPONSES=["Start with arrays."]):
            response = self.client.post(self.url("muse:conversation-messages", conversation.id),
                                        {"content": "Where do I start with DSA?"}, content_type="application/json")
        self.assert_status(response, 201, "POST .../messages/")
        data = self.json_body(response)
        self.assertEqual((data.get("role"), data.get("content")), ("assistant", "Start with arrays."),
                         f'Expected {{"role": "assistant", "content": "Start with arrays."}}, got {data}.')
        detail = self.json_body(self.client.get(self.url("muse:conversation-detail", conversation.id)))
        roles = [(m.get("role"), m.get("content")) for m in detail.get("messages", [])]
        self.assertEqual(roles, [("user", "Where do I start with DSA?"), ("assistant", "Start with arrays.")],
                         f"Both messages should be saved, user first. The conversation has: {roles}.")

    def test_04_prompt_template(self):
        """build_messages() turns the template into a system message, then the new human message"""
        build_messages = self.attr("muse.prompts", "build_messages")
        conversation = self.Conversation.objects.create(title="Prep")
        messages = build_messages(conversation, "Hello Muse")
        kinds = [type(m).__name__ for m in messages]
        self.assertEqual(kinds, ["SystemMessage", "HumanMessage"],
                         f"For a new conversation expect [SystemMessage, HumanMessage], got {kinds}.")
        self.assertIn("Muse", messages[0].text, "The system message should tell the model it is Muse.")
        self.assertEqual(messages[1].text, "Hello Muse", "The last message should be what she just typed.")

    def test_05_memory(self):
        """chat() sends earlier messages to the model, oldest first, before the new one"""
        chat = self.attr("muse.services", "chat")
        conversation = self.Conversation.objects.create(title="Prep")
        model = recording_model("Hi Mina!", "You said your name is Mina.")
        chat(conversation, "My name is Mina.", model=model)
        reply = chat(conversation, "What is my name?", model=model)
        self.assertEqual(reply.content, "You said your name is Mina.", "chat() should return the saved assistant Message.")
        second = self.kinds(model.seen[-1])
        expected = [("HumanMessage", "My name is Mina."), ("AIMessage", "Hi Mina!"), ("HumanMessage", "What is my name?")]
        self.assertEqual(second[0][0], "SystemMessage", "The prompt should start with the system message.")
        self.assertEqual(second[1:], expected,
                         f"On the second turn the model should see the first exchange, then the new question. It saw {second[1:]}.")

    def test_06_memory_window(self):
        """Only the last MUSE_HISTORY_LIMIT messages are re-sent (the context window is not infinite)"""
        chat = self.attr("muse.services", "chat")
        conversation = self.Conversation.objects.create(title="Prep")
        for i in range(5):
            self.Message.objects.create(conversation=conversation, role="user", content=f"old {i}")
        model = recording_model("ok")
        with override_settings(MUSE_HISTORY_LIMIT=2):
            chat(conversation, "new", model=model)
        texts = [m.text for m in model.seen[-1]][1:]
        self.assertEqual(texts, ["old 3", "old 4", "new"],
                         f"With MUSE_HISTORY_LIMIT=2 the model should see only the 2 latest messages, then the new one. It saw {texts}.")

    def test_07_errors(self):
        """A message to a missing conversation is 404, and blank content is 400"""
        missing = self.client.post(self.url("muse:conversation-messages", 999999), {"content": "hi"},
                                   content_type="application/json")
        self.assert_status(missing, 404, "a message to a conversation that does not exist")
        conversation = self.Conversation.objects.create(title="Prep")
        blank = self.client.post(self.url("muse:conversation-messages", conversation.id), {"content": " "},
                                 content_type="application/json")
        self.assert_status(blank, 400, "a blank message")
