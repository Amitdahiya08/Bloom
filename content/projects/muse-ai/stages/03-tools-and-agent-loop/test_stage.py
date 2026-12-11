"""Stage 3: Tools and your own agent loop."""
from django.test import override_settings

from bloom_test import BloomTestCase


def ai(text="", calls=()):
    """An AIMessage, optionally asking for tool calls: calls = [(name, args, id), ...]."""
    from langchain_core.messages import AIMessage

    return AIMessage(content=text, tool_calls=[{"name": n, "args": a, "id": i} for n, a, i in calls])


def recording_model(*replies):
    """A fake chat model written by the test: it plays `replies` (then loops) and remembers every prompt."""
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


class AgentTests(BloomTestCase):
    def setUp(self):
        self.StudyTask = self.model("muse", "StudyTask")

    def question(self):
        from langchain_core.messages import HumanMessage

        return [HumanMessage("Remind me to study SQL joins")]

    def test_01_tools(self):
        """muse/tools.py has TOOLS: LangChain tools add_study_task and list_study_tasks, each with a description"""
        from langchain_core.tools import BaseTool

        self.require_fields(self.StudyTask, "title", "done", "created_at")
        tools = self.attr("muse.tools", "TOOLS")
        names = sorted(getattr(t, "name", "?") for t in tools)
        self.assertTrue({"add_study_task", "list_study_tasks"} <= set(names),
                        f"TOOLS should include add_study_task and list_study_tasks, it has {names}.")
        for t in tools:
            self.assertIsInstance(t, BaseTool, f"{t!r} should be a LangChain tool: put @tool above the function.")
            self.assertTrue((t.description or "").strip(),
                            f"The tool {t.name} needs a docstring: it is the description the model reads.")

    def test_02_tools_work(self):
        """add_study_task creates a StudyTask and list_study_tasks lists the open ones"""
        add = self.attr("muse.tools", "add_study_task")
        list_tasks = self.attr("muse.tools", "list_study_tasks")
        add.invoke({"title": "SQL joins"})
        self.assertTrue(self.StudyTask.objects.filter(title="SQL joins").exists(),
                        "Invoking add_study_task with a title should save a StudyTask with that title.")
        listing = list_tasks.invoke({})
        self.assertIn("SQL joins", listing, f"list_study_tasks should mention open tasks, it returned {listing!r}.")

    def test_03_agent_runs_a_tool(self):
        """run_agent() runs the tool the model asks for, then returns the model's final answer"""
        run_agent = self.attr("muse.agent", "run_agent")
        tools = self.attr("muse.tools", "TOOLS")
        model = recording_model(ai(calls=[("add_study_task", {"title": "SQL joins"}, "call_1")]), ai("Added SQL joins!"))
        result = run_agent(self.question(), model=model, tools=tools, max_steps=5)
        self.assertEqual((result.reply, result.stopped), ("Added SQL joins!", "final_answer"),
                         f'Expected reply "Added SQL joins!" and stopped "final_answer", got {result.reply!r}, {result.stopped!r}.')
        self.assertTrue(self.StudyTask.objects.filter(title="SQL joins").exists(), "The tool the model asked for should really run.")
        self.assertEqual([s.get("tool") for s in result.steps], ["add_study_task"],
                         f'result.steps should hold one step with "tool": "add_study_task", got {result.steps}.')

    def test_04_results_go_back_to_the_model(self):
        """The tool's result goes back to the model as a ToolMessage with the matching tool_call_id"""
        from langchain_core.messages import ToolMessage

        run_agent = self.attr("muse.agent", "run_agent")
        model = recording_model(ai(calls=[("add_study_task", {"title": "Graphs"}, "call_7")]), ai("Done"))
        run_agent(self.question(), model=model, tools=self.attr("muse.tools", "TOOLS"), max_steps=5)
        self.assertEqual(len(model.seen), 2, f"The model should be called twice (tool call, then answer), it was called {len(model.seen)} times.")
        last = model.seen[1][-1]
        self.assertIsInstance(last, ToolMessage, f"The second call should end with a ToolMessage, it ended with {type(last).__name__}.")
        self.assertEqual(last.tool_call_id, "call_7", "The ToolMessage's tool_call_id must match the id of the tool call.")
        self.assertIn("Graphs", last.text, f"The ToolMessage should carry the tool's output, got {last.text!r}.")

    def test_05_errors_are_fed_back(self):
        """An unknown tool or bad arguments become an error ToolMessage, not a crash"""
        from langchain_core.messages import ToolMessage

        run_agent = self.attr("muse.agent", "run_agent")
        model = recording_model(
            ai(calls=[("delete_everything", {}, "call_1"), ("add_study_task", {"wrong": 1}, "call_2")]),
            ai("Sorry, I could not do that."),
        )
        try:
            result = run_agent(self.question(), model=model, tools=self.attr("muse.tools", "TOOLS"), max_steps=5)
        except Exception as exc:  # noqa: BLE001
            self.fail(f"run_agent crashed with {type(exc).__name__}: {exc}. Catch tool errors and send them back as a ToolMessage.")
        self.assertEqual(result.reply, "Sorry, I could not do that.", "After errors the loop should go on to the model's answer.")
        fed_back = [m for m in model.seen[1] if isinstance(m, ToolMessage)]
        self.assertEqual([m.tool_call_id for m in fed_back], ["call_1", "call_2"],
                         "Each failed tool call still needs its own ToolMessage, with its tool_call_id.")
        self.assertTrue(all("error" in m.text.lower() for m in fed_back),
                        f"The ToolMessages should say what went wrong (contain the word error), got {[m.text for m in fed_back]}.")

    def test_06_max_steps(self):
        """A model that never stops calling tools is stopped after max_steps model calls"""
        run_agent = self.attr("muse.agent", "run_agent")
        model = recording_model(ai(calls=[("list_study_tasks", {}, "call_loop")]))  # loops forever
        result = run_agent(self.question(), model=model, tools=self.attr("muse.tools", "TOOLS"), max_steps=3)
        self.assertEqual(len(model.seen), 3, f"With max_steps=3 the model should be called 3 times, it was called {len(model.seen)} times.")
        self.assertEqual(result.stopped, "max_steps", f'result.stopped should be "max_steps", got {result.stopped!r}.')
        self.assertTrue(result.reply, "Even when it gives up, the agent should return a short reply.")

    def test_07_chat_uses_the_agent(self):
        """POST .../messages/ runs the agent: the reply includes its steps and the task is saved"""
        conversation = self.model("muse", "Conversation").objects.create(title="Plan")
        script = [ai(calls=[("add_study_task", {"title": "Heaps"}, "call_1")]), ai("Heaps are on your list.")]
        with override_settings(MUSE_PROVIDER="fake", MUSE_FAKE_RESPONSES=script):
            response = self.client.post(self.url("muse:conversation-messages", conversation.id),
                                        {"content": "Add heaps to my list"}, content_type="application/json")
        self.assert_status(response, 201, "POST .../messages/")
        data = self.json_body(response)
        self.assertEqual(data.get("content"), "Heaps are on your list.", f"The reply should be the final answer, got {data.get('content')!r}.")
        steps = data.get("steps") or []
        self.assertEqual([s.get("tool") for s in steps], ["add_study_task"],
                         f'The reply JSON should include "steps" with the tool that ran, got {steps}.')
        self.assertTrue(self.StudyTask.objects.filter(title="Heaps").exists(), "The chat endpoint should run tools for real.")
