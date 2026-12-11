"""Stage 3: Background workers with Celery (tasks run eagerly in the checks)."""
from unittest import mock

from django.db import IntegrityError, transaction

from bloom_test import BloomTestCase

NOW = 1_900_001_000.0


class CeleryTests(BloomTestCase):
    def setUp(self):
        self.redis = self.attr("spotlight.redis_client", "get_redis")()
        self.redis.flushdb()
        self.Creator = self.model("spotlight", "Creator")
        self.Post = self.model("spotlight", "Post")
        self.Follow = self.model("spotlight", "Follow")
        self.Notification = self.model("spotlight", "Notification")
        self.require_fields(self.Follow, "follower", "creator")
        self.require_fields(self.Notification, "recipient", "post", "created_at")
        self.mina = self.Creator.objects.create(handle="mina", display_name="Mina Makes")
        self.tara = self.Creator.objects.create(handle="tara", display_name="Tara")
        self.zoe = self.Creator.objects.create(handle="zoe", display_name="Zoe")

    def follow(self, follower, creator):
        return self.Follow.objects.create(follower=follower, creator=creator)

    def test_01_celery_app(self):
        """studio/celery.py has a Celery app configured from Django settings, running tasks eagerly"""
        app = self.attr("studio.celery", "app")
        self.assertEqual(
            type(app).__name__, "Celery",
            "studio.celery.app should be a Celery(...) instance: app = Celery(\"studio\").",
        )
        self.assertTrue(
            app.conf.task_always_eager,
            "The Celery app should read CELERY_TASK_ALWAYS_EAGER = True from studio/settings.py. Check "
            'app.config_from_object("django.conf:settings", namespace="CELERY") and the setting\'s name.',
        )

    def test_02_follow_once(self):
        """Follow and Notification exist, and the database refuses a duplicate follow"""
        self.follow(self.tara, self.mina)
        try:
            with transaction.atomic():
                self.follow(self.tara, self.mina)
        except IntegrityError:
            return
        self.fail("Tara followed Mina twice. Add a UniqueConstraint on (follower, creator) to Follow, then makemigrations.")

    def test_03_process_event_task(self):
        """process_event is a Celery task: process_event.delay(post_id, kind, at) scores the post"""
        process_event = self.attr("spotlight.tasks", "process_event")
        self.assertTrue(hasattr(process_event, "delay"), "process_event needs the @shared_task decorator.")
        post = self.Post.objects.create(creator=self.mina, title="Reel")
        process_event.delay(post.id, "like", NOW)
        board = self.attr("spotlight.trending", "top")(self.redis, 10, NOW)
        self.assertEqual(
            [(int(p), float(s)) for p, s in board], [(post.id, 5.0)],
            f"After process_event.delay(post.id, \"like\", at) the post should be on the board with 5 points. Got {board}.",
        )

    def test_04_view_hands_events_to_the_queue(self):
        """The events endpoint answers 202 after handing the event to process_event.delay"""
        process_event = self.attr("spotlight.tasks", "process_event")
        post = self.Post.objects.create(creator=self.mina, title="Reel")
        with mock.patch.object(process_event, "delay") as delay, mock.patch("spotlight.clock.now", return_value=NOW):
            response = self.client.post(
                self.url("spotlight:post-events", pk=post.id), {"kind": "view"}, content_type="application/json"
            )
        self.assert_status(response, 202, "posting an event")
        if not delay.called:
            self.fail("The view did not call process_event.delay(...). Queue the event instead of scoring it inside the request.")
        self.assertEqual(
            tuple(delay.call_args.args), (post.id, "view", NOW),
            f"Expected process_event.delay(post.id, kind, clock.now()), got delay{tuple(delay.call_args.args)}.",
        )

    def test_05_new_post_fans_out_after_commit(self):
        """Publishing a post queues fan_out_new_post on commit, and every follower gets one notification"""
        self.follow(self.tara, self.mina)
        self.follow(self.zoe, self.mina)
        with self.captureOnCommitCallbacks(execute=True) as callbacks:
            response = self.client.post(
                self.url("spotlight:post-list"), {"creator": "mina", "title": "New drop"}, content_type="application/json"
            )
        self.assert_status(response, 201, "publishing a post")
        self.assertTrue(
            callbacks,
            "Nothing was registered with transaction.on_commit. Queue the fan-out with "
            "transaction.on_commit(lambda: tasks.fan_out_new_post.delay(post.id)).",
        )
        got = sorted(self.Notification.objects.values_list("recipient__handle", flat=True))
        self.assertEqual(got, ["tara", "zoe"], f"Both followers (and only them) should be notified. Got {got}.")

    def test_06_fan_out_is_safe_to_repeat(self):
        """Running fan_out_new_post twice (at-least-once delivery) still gives one notification each"""
        fan_out = self.attr("spotlight.tasks", "fan_out_new_post")
        self.follow(self.tara, self.mina)
        post = self.Post.objects.create(creator=self.mina, title="Drop")
        first = fan_out.delay(post.id).get()
        fan_out.delay(post.id)
        self.assertEqual(first, 1, f"fan_out_new_post should return the number of followers (1). It returned {first!r}.")
        self.assertEqual(
            self.Notification.objects.count(), 1,
            "The second run created duplicate notifications. Add a UniqueConstraint on (recipient, post) "
            "and use bulk_create(..., ignore_conflicts=True).",
        )

    def test_07_notifications_endpoint(self):
        """GET /api/spotlight/creators/<handle>/notifications/ lists the newest notifications first"""
        fan_out = self.attr("spotlight.tasks", "fan_out_new_post")
        self.follow(self.tara, self.mina)
        for title in ("First", "Second"):
            fan_out.delay(self.Post.objects.create(creator=self.mina, title=title).id)
        response = self.client.get(self.url("spotlight:creator-notifications", handle="tara"))
        self.assert_status(response, 200, "GET /api/spotlight/creators/tara/notifications/")
        body = self.json_body(response)
        self.assertIsInstance(body, list, "The notifications endpoint should return a JSON list.")
        titles = [n.get("post_title") for n in body]
        self.assertEqual(titles, ["Second", "First"], f'Expected "post_title" newest first: ["Second", "First"]. Got {titles}.')
        self.assertEqual(body[0].get("creator"), "mina", 'Each notification should include "creator" (the handle who posted).')
