"""Stage 2: Trending now, with Redis sorted sets and time decay."""
from unittest import mock

from django.db import connection
from django.test.utils import CaptureQueriesContext

from bloom_test import BloomTestCase

HOUR = 3600
NOW = 1_900_001_000.0  # a fixed moment, a few minutes into an hour; tests never read the real clock


class TrendingTests(BloomTestCase):
    def setUp(self):
        self.redis = self.attr("spotlight.redis_client", "get_redis")()
        self.redis.flushdb()
        Creator = self.model("spotlight", "Creator")
        Post = self.model("spotlight", "Post")
        self.mina = Creator.objects.create(handle="mina", display_name="Mina Makes")
        self.reel = Post.objects.create(creator=self.mina, title="Sunset reel")
        self.vlog = Post.objects.create(creator=self.mina, title="Cafe vlog")

    def record(self, post, kind, at=NOW):
        self.attr("spotlight.trending", "record")(self.redis, post.id, kind, at)

    def top(self, limit=10, at=NOW):
        return self.attr("spotlight.trending", "top")(self.redis, limit, at)

    def send(self, post, kind):
        with mock.patch("spotlight.clock.now", return_value=NOW):
            return self.client.post(
                self.url("spotlight:post-events", pk=post.id), {"kind": kind}, content_type="application/json"
            )

    def test_01_one_like_on_the_board(self):
        """trending.record() then trending.top() puts the post on the board: a like is worth 5 points"""
        self.record(self.reel, "like")
        board = self.top()
        self.assertEqual(
            [(int(p), float(s)) for p, s in board], [(self.reel.id, 5.0)],
            f"After one like, top() should return [({self.reel.id}, 5.0)]: (post id as an int, score). Got {board}.",
        )

    def test_02_likes_beat_views(self):
        """A view is 1 point and a like is 5, and top() lists the hottest post first"""
        for _ in range(3):
            self.record(self.vlog, "view")
        self.record(self.reel, "like")
        board = self.top()
        self.assertEqual(
            [(int(p), float(s)) for p, s in board], [(self.reel.id, 5.0), (self.vlog.id, 3.0)],
            f"Expected the liked reel (5 points) above the vlog with 3 views (3 points). Got {board}. "
            "Use ZINCRBY to add points and ZREVRANGE ... WITHSCORES to read highest first.",
        )
        self.assertEqual(len(self.top(limit=1)), 1, "top(limit=1) should return just one post.")

    def test_03_older_hours_count_less(self):
        """An event from an hour ago counts half, and one from 6 hours ago has left the window"""
        self.record(self.reel, "like", at=NOW - HOUR)
        self.record(self.vlog, "like", at=NOW - 6 * HOUR)
        board = [(int(p), float(s)) for p, s in self.top()]
        self.assertEqual(
            board, [(self.reel.id, 2.5)],
            "Expected only the reel, with 5 x 0.5 = 2.5 points (one hour old, so half weight). The vlog's "
            f"like is 6 hours old and outside the 6-hour window (this hour and the 5 before it). Got {board}. "
            "Check the weights you pass to ZUNIONSTORE: 0.5 ** age for age in range(6).",
        )

    def test_04_hour_buckets_expire(self):
        """Each hour's sorted set is called spotlight:trending:<hour> and expires on its own"""
        self.record(self.reel, "view")
        key = f"spotlight:trending:{int(NOW // HOUR)}"
        ttl = self.redis.ttl(key)
        self.assertTrue(
            HOUR < ttl <= 7 * HOUR,
            f'Expected the key "{key}" to exist with a TTL of about 7 hours (the window plus one), so old '
            f"hours clean themselves up. Its TTL is {ttl} (-2 means no such key: check the key name; -1 means "
            "it never expires: call EXPIRE).",
        )

    def test_05_events_endpoint(self):
        """POST /api/spotlight/posts/<id>/events/ answers 202, rejects an unknown kind (400) and post (404)"""
        response = self.send(self.reel, "like")
        self.assert_status(response, 202, 'POST {"kind": "like"} to the events endpoint')
        self.assertEqual(
            [int(p) for p, _ in self.top()], [self.reel.id],
            "The like was accepted but the reel is not on the board. The view should record it with the "
            "time from clock.now() (import the module: from spotlight import clock).",
        )
        self.assert_status(self.send(self.reel, "dislike"), 400, 'an event with kind "dislike"')
        with mock.patch("spotlight.clock.now", return_value=NOW):
            missing = self.client.post("/api/spotlight/posts/999999/events/", {"kind": "view"}, content_type="application/json")
        self.assert_status(missing, 404, "an event for a post that does not exist")

    def test_06_trending_endpoint(self):
        """GET /api/spotlight/trending/ lists hot posts with title, creator and score, in one DB query"""
        self.send(self.vlog, "view")
        self.send(self.reel, "like")
        with mock.patch("spotlight.clock.now", return_value=NOW), CaptureQueriesContext(connection) as queries:
            response = self.client.get(self.url("spotlight:trending"))
        self.assert_status(response, 200, "GET /api/spotlight/trending/")
        results = self.json_body(response).get("results")
        self.assertIsInstance(results, list, 'The trending JSON should look like {"results": [...]}.')
        got = [(r.get("post", {}).get("title"), r.get("post", {}).get("creator"), r.get("score")) for r in results]
        self.assertEqual(
            got, [("Sunset reel", "mina", 5.0), ("Cafe vlog", "mina", 1.0)],
            'Expected [{"post": {"id", "title", "creator"}, "score"}, ...] hottest first, creator as the handle. '
            f"Got {got}.",
        )
        self.assertLessEqual(
            len(queries), 1,
            f"Loading the trending posts took {len(queries)} database queries. Load them all at once "
            "(in_bulk or filter(id__in=...) with select_related) instead of one query per post.",
        )
        with mock.patch("spotlight.clock.now", return_value=NOW):
            one = self.json_body(self.client.get(self.url("spotlight:trending") + "?limit=1"))
        self.assertEqual(len(one.get("results", [])), 1, "?limit=1 should return one post.")
