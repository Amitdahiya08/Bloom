"""Stage 4: RAG. Muse answers from your notes, with citations."""
from django.test import override_settings

from bloom_test import BloomTestCase

SQL = ("SQL indexes", "An index is a sorted lookup structure, like a library card catalogue. A B-tree index lets the "
       "database find rows without scanning the whole table, so reads get fast while every write pays a little "
       "to update the index.")
SIGNALS = ("Django signals", "Signals let one part of a Django app react when something happens elsewhere, for example "
           "post_save runs after a model is saved. Use them sparingly because they hide control flow.")
RESUME = ("Resume tips", "Start every bullet with an action verb, add a number you measured, and keep the resume to "
          "one page for a junior role.")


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

    return RecordingModel(responses=[AIMessage(r) for r in replies], seen=[])


class RagTests(BloomTestCase):
    def setUp(self):
        self.Note = self.model("muse", "Note")

    def add_notes(self):
        return [self.Note.objects.create(title=t, body=b) for t, b in (SQL, SIGNALS, RESUME)]

    def test_01_notes_api(self):
        """POST /api/muse/notes/ saves a note (201) and GET lists it"""
        self.require_fields(self.Note, "title", "body", "created_at")
        response = self.client.post(self.url("muse:note-list"), {"title": SQL[0], "body": SQL[1]},
                                    content_type="application/json")
        self.assert_status(response, 201, "POST /api/muse/notes/")
        listing = self.json_body(self.client.get(self.url("muse:note-list")))
        rows = listing.get("results", listing) if isinstance(listing, dict) else listing
        self.assertIn(SQL[0], [n.get("title") for n in rows], "GET /api/muse/notes/ should list the saved note.")

    def test_02_chunking(self):
        """chunk_text() makes overlapping windows of words that cover the whole text"""
        chunk_text = self.attr("muse.rag", "chunk_text")
        words = [f"w{i}" for i in range(200)]
        chunks = chunk_text(" ".join(words), max_words=80, overlap=20)
        firsts = [c.split()[0] for c in chunks]
        self.assertEqual(firsts, ["w0", "w60", "w120"],
                         f"With 200 words, max_words=80 and overlap=20, chunks should start at w0, w60, w120. They start at {firsts}.")
        self.assertTrue(all(len(c.split()) <= 80 for c in chunks), "No chunk may have more than max_words words.")
        self.assertEqual(chunks[-1].split()[-1], "w199", "The last chunk should end with the last word.")
        self.assertEqual(chunk_text("just a short note"), ["just a short note"], "A short text is one chunk.")
        self.assertEqual(chunk_text("   "), [], "Empty text gives no chunks.")
        with self.assertRaises(ValueError, msg="overlap >= max_words would never move forward: raise ValueError."):
            chunk_text("a b c", max_words=10, overlap=10)

    def test_03_retrieval_finds_the_right_note(self):
        """build_index() + retrieve() put the most relevant note first and skip unrelated ones"""
        build_index = self.attr("muse.rag", "build_index")
        retrieve = self.attr("muse.rag", "retrieve")
        store = build_index(self.add_notes())
        top = [d.metadata.get("title") for d in retrieve(store, "How does a database index make queries fast?")]
        self.assertTrue(top and top[0] == SQL[0], f'The index question should retrieve "SQL indexes" first, got {top}.')
        self.assertNotIn(SIGNALS[0], top, f"Unrelated notes (score below MIN_SCORE) should be skipped, got {top}.")
        nothing = retrieve(store, "What is the capital of France?")
        self.assertEqual(nothing, [], f"A question no note is about should retrieve nothing, got {[d.metadata for d in nothing]}.")

    def test_04_embeddings_are_swappable(self):
        """build_index(notes, embeddings=...) works with any LangChain Embeddings, e.g. DeterministicFakeEmbedding"""
        from langchain_core.embeddings import DeterministicFakeEmbedding
        from langchain_core.vectorstores import InMemoryVectorStore

        build_index = self.attr("muse.rag", "build_index")
        store = build_index(self.add_notes(), embeddings=DeterministicFakeEmbedding(size=32))
        self.assertIsInstance(store, InMemoryVectorStore, "build_index() should return LangChain's InMemoryVectorStore.")
        hit = store.similarity_search(RESUME[1], k=1)
        self.assertTrue(hit and hit[0].metadata.get("title") == RESUME[0],
                        'Each chunk should be a Document with metadata {"note_id", "title"}, stored with the embeddings you pass in.')

    def test_05_answer_uses_the_notes(self):
        """answer_question() puts the retrieved notes in the prompt, numbered, and returns citations"""
        answer_question = self.attr("muse.services", "answer_question")
        notes = self.add_notes()
        model = recording_model("An index avoids a full table scan [1].")
        answer = answer_question("How does a database index make queries fast?", model=model)
        prompt = "\n".join(m.text for m in model.seen[-1])
        self.assertIn("B-tree index", prompt, "The prompt sent to the model should contain the retrieved note text.")
        self.assertIn("[1]", prompt, "Number the retrieved chunks like [1] so the model can cite them.")
        self.assertEqual(answer.reply, "An index avoids a full table scan [1].", "answer.reply should be the model's answer.")
        self.assertEqual(answer.citations, [{"note_id": notes[0].id, "title": SQL[0]}],
                         f'answer.citations should be [{{"note_id": ..., "title": "SQL indexes"}}], got {answer.citations}.')

    def test_06_ask_endpoint_cites(self):
        """POST /api/muse/ask/ answers with "citations" (and [] when no note matches)"""
        self.add_notes()
        with override_settings(MUSE_PROVIDER="fake", MUSE_FAKE_RESPONSES=["Use post_save [1]."]):
            hit = self.json_body(self.client.post(self.url("muse:ask"), {"message": "What happens after a model is saved in Django?"},
                                                  content_type="application/json"))
            miss = self.json_body(self.client.post(self.url("muse:ask"), {"message": "What is the capital of France?"},
                                                   content_type="application/json"))
        titles = [c.get("title") for c in hit.get("citations") or []]
        self.assertEqual(titles, [SIGNALS[0]], f'Expected "citations" with the Django signals note, got {hit.get("citations")}.')
        self.assertEqual(miss.get("citations"), [], f'With no matching note "citations" should be [], got {miss.get("citations")}.')
