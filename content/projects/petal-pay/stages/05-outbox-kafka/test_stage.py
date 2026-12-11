"""Stage 5: Events through a transactional outbox to Kafka."""
import io

from django.core.management import call_command

from bloom_test import BloomTestCase


class FlakyBus:
    """A bus that accepts `ok` messages, then fails like a broker that went away."""

    def __init__(self, ok):
        self.ok = ok
        self.published = []

    def publish(self, topic, key, value):
        if len(self.published) >= self.ok:
            raise ConnectionError("broker unavailable")
        self.published.append(value)


class OutboxTests(BloomTestCase):
    def setUp(self):
        self.attr("pay.redis_client", "get_redis")().flushall()
        self.Wallet = self.model("pay", "Wallet")
        self.Outbox = self.model("pay", "OutboxEvent")
        self.require_fields(self.Outbox, "event_id", "topic", "key", "event_type", "payload", "created_at", "published_at")
        top_up = self.attr("pay.services", "top_up")
        self.mina = self.Wallet.objects.create(name="Mina")
        self.tara = self.Wallet.objects.create(name="Tara")
        top_up(self.mina, 100_000)

    def send(self, amount):
        body = {"from_wallet": self.mina.id, "to_wallet": self.tara.id, "amount": amount}
        return self.client.post(self.url("pay:transfer-list"), body, content_type="application/json")

    def relay(self, bus):
        return self.attr("pay.outbox", "relay_outbox")(bus)

    def test_01_top_up_writes_an_event(self):
        """A top-up writes one wallet.topped_up event to the outbox, not yet published"""
        events = list(self.Outbox.objects.filter(event_type="wallet.topped_up"))
        self.assertEqual(len(events), 1, "top_up() should record exactly one wallet.topped_up OutboxEvent.")
        self.assertEqual(events[0].payload.get("amount"), 100_000, 'Its payload should include "amount": 100000.')
        self.assertIsNone(events[0].published_at, "A new outbox event is not published yet (published_at is None).")

    def test_02_transfer_writes_an_event(self):
        """A transfer writes one transfer.completed event, keyed by the sender's wallet id"""
        self.assert_status(self.send(30_000), 201, "a transfer")
        event = self.Outbox.objects.filter(event_type="transfer.completed").first()
        self.assertIsNotNone(event, "A transfer should record a transfer.completed OutboxEvent.")
        for field, expected in {"from_wallet": self.mina.id, "to_wallet": self.tara.id, "amount": 30_000}.items():
            self.assertEqual(event.payload.get(field), expected, f'The payload should have "{field}": {expected}.')
        self.assertEqual(event.key, str(self.mina.id), "The event key is the sender's wallet id as a string.")

    def test_03_no_money_no_event(self):
        """A refused transfer (not enough money) writes no event"""
        self.assert_status(self.send(100_001), 409, "a transfer bigger than the balance")
        self.assertFalse(self.Outbox.objects.filter(event_type="transfer.completed").exists(),
                         "A refused transfer must not leave an event behind. Write the event inside the same "
                         "transaction.atomic() block as post_journal.")

    def test_04_relay_publishes_in_order(self):
        """relay_outbox(bus) publishes waiting events oldest first, marks them published, and does not resend them"""
        InMemoryBus = self.attr("pay.events", "InMemoryBus")
        self.assert_status(self.send(30_000), 201, "a transfer")
        bus = InMemoryBus()
        self.assertEqual(self.relay(bus), 2, "relay_outbox should return how many events it published (here 2).")
        types = [m.value.get("type") for m in bus.messages]
        self.assertEqual(types, ["wallet.topped_up", "transfer.completed"],
                         'Messages go out oldest first, each value like {"event_id", "type", "occurred_at", "data"}.')
        self.assertTrue(all(m.value.get("event_id") for m in bus.messages), 'Each message value needs its "event_id".')
        self.assertFalse(self.Outbox.objects.filter(published_at__isnull=True).exists(), "Published events get a published_at.")
        self.assertEqual(self.relay(bus), 0, "A second run has nothing left to publish.")

    def test_05_broker_down(self):
        """If the bus fails, the failed event stays unpublished and goes out on the next run"""
        InMemoryBus = self.attr("pay.events", "InMemoryBus")
        self.assert_status(self.send(30_000), 201, "a transfer")
        try:
            self.relay(FlakyBus(ok=1))
        except Exception:  # stopping by raising is fine; so is returning early
            pass
        self.assertEqual(self.Outbox.objects.filter(published_at__isnull=True).count(), 1,
                         "Mark each event published right after the bus accepts it, so only the failed one is left.")
        bus = InMemoryBus()
        self.relay(bus)
        self.assertEqual([m.value.get("type") for m in bus.messages], ["transfer.completed"],
                         "The next run should publish only the event that failed.")

    def test_06_buses(self):
        """get_bus() is the in-memory bus by default, and KafkaBus can be created without a running Kafka"""
        get_bus = self.attr("pay.events", "get_bus")
        InMemoryBus = self.attr("pay.events", "InMemoryBus")
        KafkaBus = self.attr("pay.events", "KafkaBus")
        self.assertIsInstance(get_bus(), InMemoryBus, 'With PAY_EVENT_BUS = "memory", get_bus() returns an InMemoryBus.')
        try:
            bus = KafkaBus("localhost:9092")
        except Exception as exc:
            self.fail(f"KafkaBus('localhost:9092') tried to reach Kafka when it was created ({type(exc).__name__}). "
                      "Create the KafkaProducer on the first publish instead, inside the method.")
        self.assertTrue(callable(getattr(bus, "publish", None)), "KafkaBus needs a publish(topic, key, value) method.")

    def test_07_command(self):
        """manage.py relay_outbox publishes the waiting events"""
        out = io.StringIO()
        call_command("relay_outbox", stdout=out)
        self.assertIn("Relayed 1", out.getvalue(), 'The command should print "Relayed 1 event(s)." here.')
        self.assertFalse(self.Outbox.objects.filter(published_at__isnull=True).exists(), "The command should publish every waiting event.")
