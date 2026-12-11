"""Stage 1: Redis, the shared cache."""
from django.conf import settings

from bloom_test import BloomTestCase


class RedisCacheTests(BloomTestCase):
    def setUp(self):
        get_redis = self.attr("spotlight.redis_client", "get_redis")
        self.redis = get_redis()
        self.redis.flushdb()
        self.Creator = self.model("spotlight", "Creator")
        self.Post = self.model("spotlight", "Post")

    def make_mina(self):
        self.require_fields(self.Creator, "handle", "display_name")
        return self.Creator.objects.create(handle="mina", display_name="Mina Makes")

    def test_01_redis_client(self):
        """get_redis() returns one Redis client that can store and read a value"""
        get_redis = self.attr("spotlight.redis_client", "get_redis")
        client = get_redis()
        self.assertTrue(
            type(client).__module__.startswith("fakeredis"),
            "With SPOTLIGHT_REDIS_URL empty, get_redis() should return the local fake "
            f"(fakeredis.FakeRedis), but it returned {type(client).__name__}. Bloom's checks never "
            "talk to a real server: check the if/else in spotlight/redis_client.py, and that "
            "SPOTLIGHT_REDIS_URL is not set in your terminal.",
        )
        self.assertIs(
            get_redis(), client,
            "get_redis() should return the SAME client every time (put @cache on it). A new fake "
            "Redis per call would start empty every time, so nothing you store would be found again.",
        )
        client.set("spotlight:hello", "world")
        self.assertEqual(
            client.get("spotlight:hello"), "world",
            'Reading back a value should give the text "world", not bytes. Create the client with '
            "decode_responses=True.",
        )

    def test_02_publish_a_post(self):
        """POST /api/spotlight/posts/ with a creator handle and a title creates a post (201)"""
        self.make_mina()
        self.require_fields(self.Post, "creator", "title", "created_at")
        response = self.client.post(
            self.url("spotlight:post-list"), {"creator": "mina", "title": "My first reel"},
            content_type="application/json",
        )
        self.assert_status(response, 201, "POST /api/spotlight/posts/")
        body = self.json_body(response)
        for key in ("id", "creator", "title", "created_at"):
            self.assertIn(key, body, f'The new post\'s JSON should include "{key}". It has: {", ".join(body)}.')
        self.assertEqual(body["creator"], "mina", 'The post\'s "creator" should be the handle ("mina"), not an id. Use a SlugRelatedField.')
        self.assertEqual(self.Post.objects.count(), 1, "One post should be saved in the database.")

    def test_03_list_posts(self):
        """GET /api/spotlight/posts/ lists posts, newest first"""
        mina = self.make_mina()
        self.Post.objects.create(creator=mina, title="Older")
        self.Post.objects.create(creator=mina, title="Newer")
        response = self.client.get(self.url("spotlight:post-list"))
        self.assert_status(response, 200, "GET /api/spotlight/posts/")
        body = self.json_body(response)
        items = body["results"] if isinstance(body, dict) and "results" in body else body
        titles = [p.get("title") for p in items]
        self.assertEqual(titles, ["Newer", "Older"], f"Posts should come newest first. Got {titles}. Add ordering to Post.Meta.")

    def test_04_creator_profile(self):
        """GET /api/spotlight/creators/<handle>/ shows the profile, and an unknown handle answers 404"""
        mina = self.make_mina()
        self.Post.objects.create(creator=mina, title="Hello")
        response = self.client.get(self.url("spotlight:creator-detail", handle="mina"))
        self.assert_status(response, 200, "GET /api/spotlight/creators/mina/")
        body = self.json_body(response)
        self.assertEqual(body.get("handle"), "mina", f'The profile should have "handle": "mina". Got {body}.')
        self.assertEqual(body.get("display_name"), "Mina Makes", 'The profile should include "display_name".')
        self.assertEqual(body.get("post_count"), 1, f'"post_count" should be 1. Got {body.get("post_count")}.')
        self.assertEqual(
            [p.get("title") for p in body.get("latest_posts", [])], ["Hello"],
            '"latest_posts" should list the creator\'s newest posts, each with at least "id" and "title".',
        )
        missing = self.client.get(self.url("spotlight:creator-detail", handle="nobody"))
        self.assert_status(missing, 404, "a creator handle that does not exist")

    def test_05_profile_is_cached_in_redis(self):
        """The second profile request is answered from Redis, with zero database queries"""
        self.make_mina()
        url = self.url("spotlight:creator-detail", handle="mina")
        self.assert_status(self.client.get(url), 200, "the first profile request")
        ttl = self.redis.ttl("spotlight:creator:mina")
        self.assertTrue(
            0 < ttl <= settings.SPOTLIGHT_CACHE_SECONDS,
            'After the first request, Redis should hold the key "spotlight:creator:mina" with a TTL of '
            f"SPOTLIGHT_CACHE_SECONDS. Its TTL is {ttl} (-2 means the key does not exist, -1 means it "
            "never expires: pass ex=... to set()).",
        )
        try:
            with self.assertNumQueries(0):
                again = self.client.get(url)
        except AssertionError:
            self.fail(
                "The second profile request still queried the database. Look in Redis first and "
                "return the cached JSON when it is there (cache-aside)."
            )
        self.assert_status(again, 200, "the cached profile request")
        self.assertEqual(self.json_body(again).get("handle"), "mina", "The cached profile should be the same JSON as the first one.")

    def test_06_new_post_invalidates_the_cache(self):
        """Publishing a post deletes the cached profile, so the next request shows the new count"""
        self.make_mina()
        url = self.url("spotlight:creator-detail", handle="mina")
        self.assertEqual(self.json_body(self.client.get(url)).get("post_count"), 0, '"post_count" should start at 0.')
        created = self.client.post(
            self.url("spotlight:post-list"), {"creator": "mina", "title": "Fresh"}, content_type="application/json"
        )
        self.assert_status(created, 201, "publishing a post")
        self.assertEqual(
            self.json_body(self.client.get(url)).get("post_count"), 1,
            "After a new post the profile still shows the old count: the cached copy was not deleted. "
            "In publish_post, delete the key spotlight:creator:<handle> after saving the post.",
        )
