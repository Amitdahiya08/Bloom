"""Stage 5: Logs, request IDs and metrics."""
import json
import logging

from django.http import HttpResponse
from django.test import RequestFactory

from bloom_test import BloomTestCase


class ObservabilityTests(BloomTestCase):
    def setUp(self):
        self.attr("spotlight.redis_client", "get_redis")().flushdb()
        Creator = self.model("spotlight", "Creator")
        self.Post = self.model("spotlight", "Post")
        self.mina = Creator.objects.create(handle="mina", display_name="Mina Makes")
        self.tara = Creator.objects.create(handle="tara", display_name="Tara")

    def send_event(self, post, kind="view", **headers):
        return self.client.post(
            self.url("spotlight:post-events", pk=post.id), {"kind": kind}, content_type="application/json", headers=headers
        )

    def test_01_every_response_has_a_request_id(self):
        """Every response carries an X-Request-ID header, a new one per request"""
        first = self.client.get(self.url("spotlight:trending"))
        second = self.client.get(self.url("spotlight:trending"))
        ids = first.headers.get("X-Request-ID"), second.headers.get("X-Request-ID")
        self.assertTrue(
            all(ids),
            "Responses have no X-Request-ID header. Add spotlight.observability.RequestIdMiddleware to "
            "MIDDLEWARE (at the top) and set response[\"X-Request-ID\"] in it.",
        )
        self.assertNotEqual(ids[0], ids[1], "Two requests got the same request ID. Make a new one each time (uuid.uuid4().hex).")

    def test_02_incoming_request_id_is_kept(self):
        """A request that arrives with X-Request-ID keeps it, so one ID follows the request across services"""
        response = self.client.get(self.url("spotlight:trending"), headers={"X-Request-ID": "checkout-42"})
        self.assertEqual(
            response.headers.get("X-Request-ID"), "checkout-42",
            "The request arrived with X-Request-ID: checkout-42, so the response should send the same ID back.",
        )

    def test_03_json_log_lines_carry_the_request_id(self):
        """JsonFormatter writes one JSON object with level, logger, message, request_id and extra fields"""
        Middleware = self.attr("spotlight.observability", "RequestIdMiddleware")
        JsonFormatter = self.attr("spotlight.observability", "JsonFormatter")
        current_request_id = self.attr("spotlight.observability", "current_request_id")
        seen = {}

        def view(request):
            record = logging.LogRecord("spotlight.views", logging.INFO, __file__, 1, "event accepted", None, None)
            record.post_id = 7
            seen["line"] = JsonFormatter().format(record)
            seen["id"] = current_request_id()
            return HttpResponse("ok")

        Middleware(view)(RequestFactory().get("/", headers={"X-Request-ID": "req-abc"}))
        self.assertEqual(seen.get("id"), "req-abc", f"current_request_id() inside the request should be \"req-abc\". Got {seen.get('id')!r}.")
        try:
            line = json.loads(seen["line"])
        except (TypeError, ValueError):
            self.fail(f"JsonFormatter.format() should return a JSON string. It returned: {seen.get('line')!r}")
        expected = {"level": "INFO", "logger": "spotlight.views", "message": "event accepted", "request_id": "req-abc", "post_id": 7}
        wrong = {k: line.get(k) for k, v in expected.items() if line.get(k) != v}
        self.assertFalse(wrong, f"Expected the log line to include {expected}. These fields were different or missing: {wrong}.")
        self.assertIsNone(current_request_id(), "After the request, current_request_id() should be None again (reset the ContextVar in finally).")

    def test_04_spotlight_logs_use_json(self):
        """The "spotlight" logger writes through a handler that uses JsonFormatter"""
        JsonFormatter = self.attr("spotlight.observability", "JsonFormatter")
        handlers = logging.getLogger("spotlight").handlers
        self.assertTrue(
            any(isinstance(h.formatter, JsonFormatter) for h in handlers),
            'The "spotlight" logger has no handler with the JSON formatter. In LOGGING, add a formatter '
            '{"()": "spotlight.observability.JsonFormatter"}, a handler that uses it, and a "spotlight" logger with that handler.',
        )

    def test_05_events_are_logged_with_fields(self):
        """Accepting an event writes an INFO log with post_id as its own field"""
        post = self.Post.objects.create(creator=self.mina, title="Reel")
        with self.assertLogs("spotlight", "INFO") as logs:
            self.assert_status(self.send_event(post), 202, "posting an event")
        with_post = [r for r in logs.records if getattr(r, "post_id", None) == post.id]
        self.assertTrue(
            with_post,
            "No log line had post_id as a field. Log with logger.info(\"event accepted\", extra={\"post_id\": post.id, ...}), "
            "using logger = logging.getLogger(__name__) in spotlight/views.py.",
        )

    def test_06_metrics_endpoint(self):
        """GET /api/spotlight/metrics shows events_accepted, events_processed and notifications_sent"""
        Follow = self.model("spotlight", "Follow")
        Follow.objects.create(follower=self.tara, creator=self.mina)
        post = self.Post.objects.create(creator=self.mina, title="Reel")
        self.send_event(post, "view")
        self.send_event(post, "like")
        self.attr("spotlight.tasks", "fan_out_new_post").delay(post.id)
        response = self.client.get("/api/spotlight/metrics")
        self.assert_status(response, 200, "GET /api/spotlight/metrics (no trailing slash)")
        counters = self.json_body(response).get("counters")
        self.assertIsInstance(counters, dict, 'Expected JSON like {"counters": {"events_accepted": 2, ...}}.')
        expected = {"events_accepted": 2, "events_processed": 2, "notifications_sent": 1}
        got = {k: counters.get(k) for k in expected}
        self.assertEqual(
            got, expected,
            f"After 2 events and a fan-out to 1 follower, expected {expected}. Got {got}. Count with "
            "metrics.incr(...) in the view (accepted), in process_event (processed) and in fan_out_new_post (sent).",
        )
