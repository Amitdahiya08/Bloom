"""Stage 3: Redis guards: idempotency keys and rate limits."""
from bloom_test import BloomTestCase

KEY = "6d0f3b2a-petal-pay-test-key"


class RedisGuardTests(BloomTestCase):
    def setUp(self):
        get_redis = self.attr("pay.redis_client", "get_redis")
        self.redis = get_redis()
        self.redis.flushall()
        self.Wallet = self.model("pay", "Wallet")
        self.Journal = self.model("pay", "Journal")
        top_up = self.attr("pay.services", "top_up")
        self.mina = self.Wallet.objects.create(name="Mina")
        self.tara = self.Wallet.objects.create(name="Tara")
        top_up(self.mina, 100_000)
        top_up(self.tara, 100_000)

    def send(self, amount=1_000, source=None, key=None):
        source = source or self.mina
        destination = self.tara if source.pk == self.mina.pk else self.mina
        body = {"from_wallet": source.id, "to_wallet": destination.id, "amount": amount}
        headers = {"Idempotency-Key": key} if key else {}
        return self.client.post(self.url("pay:transfer-list"), body, content_type="application/json", headers=headers)

    def transfers(self):
        return self.Journal.objects.filter(kind="transfer").count()

    def test_01_redis_client(self):
        """get_redis() returns one shared, working Redis client"""
        get_redis = self.attr("pay.redis_client", "get_redis")
        self.redis.set("petal", "pay")
        self.assertEqual(get_redis().get("petal"), "pay",
                         "get_redis() should return the same client every time (decorate it with @cache), "
                         "created with decode_responses=True so values come back as str.")

    def test_02_rate_limiter(self):
        """ratelimit.hit allows `limit` hits per window, then refuses with a retry_after"""
        hit = self.attr("pay.ratelimit", "hit")
        results = [hit("test:a", limit=3, window_seconds=60) for _ in range(4)]
        self.assertEqual([r.allowed for r in results], [True, True, True, False],
                         "With limit=3, the first three hits are allowed and the fourth is not.")
        self.assertTrue(1 <= results[-1].retry_after <= 60, "retry_after should be the seconds left in the window (1 to 60).")
        self.assertTrue(hit("test:b", limit=3, window_seconds=60).allowed, "Each name has its own counter.")

    def test_03_transfers_are_rate_limited(self):
        """The 11th transfer from one wallet within a minute answers 429 with Retry-After"""
        for i in range(10):
            self.assert_status(self.send(), 201, f"transfer number {i + 1} from Mina")
        response = self.send()
        self.assert_status(response, 429, "the 11th transfer from Mina in one minute")
        self.assertTrue(response.has_header("Retry-After"), "A 429 should carry a Retry-After header (seconds to wait).")
        self.assert_status(self.send(source=self.tara), 201, "Tara's first transfer (each wallet has its own limit)")

    def test_04_retry_returns_same_transfer(self):
        """The same Idempotency-Key sent twice moves the money once and answers the same both times"""
        first = self.send(5_000, key=KEY)
        self.assert_status(first, 201, "the first transfer with an Idempotency-Key")
        again = self.send(5_000, key=KEY)
        self.assert_status(again, 201, "the retry with the same Idempotency-Key")
        self.assertEqual(self.json_body(again).get("id"), self.json_body(first).get("id"),
                         "The retry should answer with the transfer made the first time (same id).")
        self.assertEqual(self.transfers(), 1, "A retry must never move the money a second time.")
        self.assertEqual(self.Wallet.objects.get(pk=self.mina.pk).balance, 95_000, "Mina paid 5000 once, so she has 95000.")

    def test_05_key_reused(self):
        """The same key with a different amount answers 422 and moves nothing"""
        self.assert_status(self.send(5_000, key=KEY), 201, "the first transfer")
        response = self.send(7_000, key=KEY)
        self.assert_status(response, 422, "the same Idempotency-Key with a different amount")
        self.assertIn("error", self.json_body(response), 'A 422 needs a JSON body like {"error": "..."}.')
        self.assertEqual(self.transfers(), 1, "A reused key must not move money.")

    def test_06_key_lives_in_redis(self):
        """The saved answer lives in Redis under idem:<key> and expires within 24 hours"""
        self.assert_status(self.send(5_000, key=KEY), 201, "a transfer with an Idempotency-Key")
        ttl = self.redis.ttl(f"idem:{KEY}")
        if ttl == -2:
            self.fail(f'Nothing was saved in Redis under "idem:{KEY}". Store the answer with the key name idem:<key>.')
        self.assertTrue(0 < ttl <= 86400, f"The saved answer should expire within 24 hours (ex=86400). Its TTL is {ttl}.")

    def test_07_no_key(self):
        """Without a key, two identical transfers are two transfers"""
        self.assert_status(self.send(1_000), 201, "a transfer without a key")
        self.assert_status(self.send(1_000), 201, "the same transfer again without a key")
        self.assertEqual(self.transfers(), 2, "Without an Idempotency-Key every request is a new transfer.")
