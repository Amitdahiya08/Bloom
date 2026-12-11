"""Stage 1: Wake Muse up. One interface, any model."""
from django.test import override_settings

from bloom_test import BloomTestCase


class OneInterfaceTests(BloomTestCase):
    def ask(self, body):
        return self.client.post(self.url("muse:ask"), body, content_type="application/json")

    def test_01_app_and_url(self):
        """The muse app is switched on and /api/muse/ask/ exists"""
        self.require_app("muse")
        self.assertEqual(self.url("muse:ask"), "/api/muse/ask/",
                         'The URL named "muse:ask" should be /api/muse/ask/. Check studio/urls.py and muse/urls.py.')

    def test_02_fake_model_is_a_chat_model(self):
        """get_chat_model("fake") returns a LangChain chat model that plays MUSE_FAKE_RESPONSES in order"""
        from langchain_core.language_models import BaseChatModel
        from langchain_core.messages import AIMessage, HumanMessage

        get_chat_model = self.attr("muse.providers", "get_chat_model")
        with override_settings(MUSE_FAKE_RESPONSES=["first", "second"]):
            model = get_chat_model("fake")
        self.assertIsInstance(model, BaseChatModel,
                              "get_chat_model() should return a LangChain chat model (a BaseChatModel subclass).")
        replies = [model.invoke([HumanMessage("hi")]) for _ in range(2)]
        self.assertIsInstance(replies[0], AIMessage, "invoke() on a chat model should return an AIMessage.")
        self.assertEqual([r.text for r in replies], ["first", "second"],
                         "The fake model should answer with MUSE_FAKE_RESPONSES, one per call, in order. "
                         "Turn each string into an AIMessage for FakeMessagesListChatModel.")

    def test_03_default_provider_comes_from_settings(self):
        """get_chat_model() with no argument uses settings.MUSE_PROVIDER, and the fake model accepts bind_tools()"""
        from langchain_core.messages import HumanMessage

        get_chat_model = self.attr("muse.providers", "get_chat_model")
        with override_settings(MUSE_PROVIDER="fake", MUSE_FAKE_RESPONSES=["from settings"]):
            model = get_chat_model()
        try:
            bound = model.bind_tools([])
        except NotImplementedError:
            self.fail("LangChain's fake models do not implement bind_tools(). Add a bind_tools(self, tools, **kwargs) "
                      "method to ScriptedChatModel that returns self.")
        self.assertEqual(bound.invoke([HumanMessage("hi")]).text, "from settings",
                         "After bind_tools() the fake model should still answer from its script.")

    def test_04_ollama_provider(self):
        """get_chat_model("ollama") builds a ChatOllama from the settings, without calling the network"""
        from langchain_ollama import ChatOllama

        get_chat_model = self.attr("muse.providers", "get_chat_model")
        with override_settings(MUSE_OLLAMA_MODEL="openchat", MUSE_OLLAMA_URL="http://localhost:11434", MUSE_TEMPERATURE=0.2):
            model = get_chat_model("ollama")
        self.assertIsInstance(model, ChatOllama, f"Expected a ChatOllama for provider ollama, got {type(model).__name__}.")
        self.assertEqual((model.model, model.base_url), ("openchat", "http://localhost:11434"),
                         "Pass model=settings.MUSE_OLLAMA_MODEL and base_url=settings.MUSE_OLLAMA_URL to ChatOllama.")
        self.assertEqual(model.temperature, 0.2, "Pass temperature=settings.MUSE_TEMPERATURE to ChatOllama.")

    def test_05_unknown_provider(self):
        """An unknown provider name raises UnknownProvider"""
        get_chat_model = self.attr("muse.providers", "get_chat_model")
        UnknownProvider = self.attr("muse.providers", "UnknownProvider")
        with self.assertRaises(UnknownProvider, msg='get_chat_model("gpt-9000") should raise UnknownProvider.'):
            get_chat_model("gpt-9000")

    def test_06_ask_endpoint(self):
        """POST /api/muse/ask/ answers {"reply", "provider"} with the configured model"""
        with override_settings(MUSE_PROVIDER="fake", MUSE_FAKE_RESPONSES=["Indexes make reads fast."]):
            response = self.ask({"message": "What is an index?"})
        self.assert_status(response, 200, "POST /api/muse/ask/")
        data = self.json_body(response)
        self.assertEqual(data.get("reply"), "Indexes make reads fast.",
                         f"The reply should be the model's answer, got {data.get('reply')!r}. Does the view use get_chat_model()?")
        self.assertEqual(data.get("provider"), "fake", f'"provider" should be settings.MUSE_PROVIDER, got {data.get("provider")!r}.')

    def test_07_ask_validates(self):
        """A missing, blank or too long message (over 4000 characters) answers 400 with an error"""
        for body, what in (({}, "no message"), ({"message": "  "}, "a blank message"), ({"message": "a" * 4001}, "4001 characters")):
            response = self.ask(body)
            self.assert_status(response, 400, f"POST /api/muse/ask/ with {what}")
            self.assertIn("error", self.json_body(response), f'A 400 answer should have an "error" key ({what}).')
