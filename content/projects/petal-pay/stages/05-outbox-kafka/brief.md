## What you will build

Every top-up and transfer announces itself. Events are saved in an outbox inside the same transaction as the money, and a relay command publishes them to an event bus: in memory by default, Kafka when you switch it on.

| Piece | Contract |
|---|---|
| `OutboxEvent` model | `event_id` (`UUIDField(default=uuid.uuid4, unique=True)`), `topic`, `key`, `event_type` (CharFields), `payload` (`JSONField`), `created_at`, `published_at` (null until published) |
| Events written | `top_up` → one `"wallet.topped_up"` event, payload `{"journal", "wallet", "amount"}`. `transfer` → one `"transfer.completed"`, payload `{"journal", "from_wallet", "to_wallet", "amount"}`, `key` = sender's wallet id as a string. Topic `"pay.ledger"`. Written in the **same transaction** as the journal: a refused transfer writes no event |
| `studio/settings.py` | `PAY_EVENT_BUS = os.environ.get("PAY_EVENT_BUS", "memory")`, `PAY_KAFKA_SERVERS = os.environ.get("PAY_KAFKA_SERVERS", "localhost:9092")` |
| `pay/events.py` | `InMemoryBus` with `publish(topic, key, value)` and a `messages` list of objects with `.topic`, `.key`, `.value`. `KafkaBus(bootstrap_servers)` with the same `publish`, creating its producer lazily. `get_bus()`: the one shared `InMemoryBus` unless `PAY_EVENT_BUS == "kafka"` |
| `pay/outbox.py` | `relay_outbox(bus) -> int`: publishes unpublished events oldest first, value `{"event_id", "type", "occurred_at", "data"}`, sets `published_at` after each successful publish, returns how many it sent. If the bus fails, the failed event and later ones stay unpublished |
| `manage.py relay_outbox` | one pass with `get_bus()`, prints `Relayed N event(s).` |

## Steps

1. **The table.** Add `OutboxEvent` to `pay/models.py` (an index on `published_at` helps the relay find work), make and apply the migration. Register it in the admin to watch events arrive. Run your checks: the model checks start passing.

2. **Record events.** In `pay/outbox.py`, `record_event(event_type, *, key, payload)` creates a row with topic `"pay.ledger"` and `key=str(key)`. In `services.py`, wrap `post_journal` and `record_event` in one `with transaction.atomic():` in both `top_up` and `transfer`. In `transfer`, keep the `try/except IntegrityError` *around* that block.

3. **The buses.** Write `pay/events.py`: a `Message` dataclass, the `EventBus` Protocol, `InMemoryBus`, `KafkaBus` (see the lesson; `from kafka import KafkaProducer` goes *inside* the method that creates the producer) and `get_bus()`. Add the two settings.

4. **The relay.** `relay_outbox(bus, *, batch_size=100)` in `pay/outbox.py`: loop over unpublished events ordered by `id`, publish, mark, count.

5. **The command.** `pay/management/commands/relay_outbox.py` calls `relay_outbox(get_bus())` and prints the count. A `--loop` flag that repeats every second is a nice extra.

6. **Watch it flow.** Make a transfer, open the outbox in the admin (unpublished), run `uv run python manage.py relay_outbox`, refresh (published). ✿ Run your checks.

## Done when

- A top-up writes one `wallet.topped_up` event, not yet published.
- A transfer writes one `transfer.completed` event keyed by the sender's wallet id; a refused transfer writes none.
- `relay_outbox` publishes oldest first, marks events published, and sends nothing twice.
- If the bus fails, the failed event stays unpublished and goes out on the next run.
- `get_bus()` is the in-memory bus by default, and `KafkaBus` can be created with no Kafka running.
- `manage.py relay_outbox` publishes the waiting events.

## Try it

Make a transfer, then:

```sh
uv run python manage.py relay_outbox
```

`Relayed 1 event(s).` Run it again: `Relayed 0 event(s).` In the admin, every outbox row now has a `published_at`. In `uv run python manage.py shell`, `from pay.events import get_bus` and print `get_bus().messages` after running the relay with `call_command("relay_outbox")` in the same shell, to see the exact messages Kafka would receive.

### Run it for real (optional)

Start a one-broker Kafka with Docker, then switch the bus (macOS/Linux first, then PowerShell):

```sh
docker run --rm --name petal-kafka -p 9092:9092 apache/kafka:4.0.0
PAY_EVENT_BUS=kafka uv run python manage.py relay_outbox --loop
```

```powershell
$env:PAY_EVENT_BUS = "kafka"; uv run python manage.py relay_outbox --loop
```

Make transfers in another terminal, and read the topic with Kafka's own consumer:

```sh
docker exec -it petal-kafka /opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic pay.ledger --from-beginning --property print.key=true
```

Each line is a key (the wallet id) and your JSON event. Bloom checks the in-memory bus only; the real broker is your bonus.

## If you get stuck

- **A refused transfer still leaves an event**: `record_event` ran outside the atomic block, or the `try/except IntegrityError` sits inside it. Put both writes in one `with transaction.atomic():` and the `try` around it.
- **The KafkaBus check takes 30 seconds and fails**: the producer is created in `__init__`. Create it on the first `publish`.
- **`relay_outbox` publishes the same events every run**: save `published_at` on each event after publishing (`event.save(update_fields=["published_at"])`).
- **`Object of type UUID is not JSON serializable`**: send `str(event.event_id)` in the message value.
