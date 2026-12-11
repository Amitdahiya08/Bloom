---
title: "Events: the outbox and Kafka"
summary: Other teams need to know when money moves. Save each event in the same transaction as the money, then a relay publishes it to Kafka, at least once and never lost.
minutes: 9
---

## Why this matters

When Mina sends Tara ₹200, more than the ledger cares. Notifications wants to push "You received ₹200". Analytics wants the number. The risk team's models want to see the pattern. If the transfer code called each of them, every new team would mean editing money code, and one slow service would slow every transfer. Real platforms **publish events** instead ("transfer.completed") to a stream, and every team reads what it needs. That stream is very often **Kafka**. Saying "we publish ledger events to Kafka through a transactional outbox" in an interview tells them you know how payment systems are wired.

## The idea

**Kafka in five words.** Kafka is a durable, append-only log of messages, run as a cluster of servers (**brokers**).

| Word | Meaning |
|---|---|
| **topic** | a named stream, like `pay.ledger` |
| **partition** | a topic is split into ordered logs; order is guaranteed *within* a partition |
| **key** | decides the partition: the same key always lands in the same partition, so all events of wallet 7 stay in order |
| **producer** | publishes messages (your relay) |
| **consumer group** | a team's set of readers; each message is read once per group, so notifications and analytics each get every event |

**The dual-write problem.** The obvious code is "commit the transfer, then publish to Kafka". Now think about failures. The commit succeeds and the process crashes before publishing: money moved, nobody hears about it. Or you publish first and the commit fails: everybody hears about a transfer that never happened. Two systems, no shared transaction.

**The transactional outbox** fixes it with something you already trust: a database transaction. The service writes the event as a row in an `OutboxEvent` table **in the same `transaction.atomic` block** as the journal. Both are saved, or neither. A separate process, the **relay**, reads unpublished rows in order, publishes each to Kafka, and marks it `published_at` only after Kafka confirms.

```mermaid
flowchart LR
    S["transfer()"] --> TX["one DB transaction"]
    TX --> J["Journal and entries"]
    TX --> O["OutboxEvent row"]
    O --> R["relay_outbox"]
    R --> K["Kafka topic pay.ledger"]
    K --> C1["notifications group"]
    K --> C2["analytics group"]
```

**At-least-once.** If the relay crashes after Kafka stored a message but before `published_at` was saved, the next run publishes it again. Events can arrive twice, never zero times. That is **at-least-once delivery**, and it is why each event carries a unique `event_id`: consumers remember the ids they processed and skip repeats, which turns at-least-once delivery into an **exactly-once effect**.

**Two buses, one interface.** Like Redis: an `EventBus` Protocol with `publish(topic, key, value)`. `InMemoryBus` appends to a list (your default and Bloom's checks). `KafkaBus` uses **kafka-python**'s `KafkaProducer`. `get_bus()` picks one from `PAY_EVENT_BUS`. `KafkaBus` imports `kafka` and creates the producer on the first `publish`, because a producer tries to reach a broker the moment it is created, and nothing should need Kafka until you actually send.

## See it in code

A bakery (not your wallet) records "order.placed" next to each order and relays later, in plain Python:

```python
outbox = []      # rows saved in the same transaction as the order

def place_order(order_id: int, total: int) -> None:
    # with transaction.atomic(): Order.objects.create(...); OutboxEvent.objects.create(...)
    outbox.append({"type": "order.placed", "data": {"order": order_id, "total": total}, "sent": False})

def relay(publish) -> int:
    sent = 0
    for row in outbox:
        if not row["sent"]:
            publish(json.dumps(row["data"]))
            row["sent"] = True       # only after publish returned
            sent += 1
    return sent
```

```text
>>> place_order(7, 45000); place_order(8, 12000)
>>> published = []
>>> relay(published.append), relay(published.append)
(2, 0)
```

What `KafkaBus` does with a real broker, in kafka-python:

```python
producer = KafkaProducer(
    bootstrap_servers="localhost:9092",
    acks="all",                                   # wait until the replicas have it
    key_serializer=str.encode,
    value_serializer=lambda value: json.dumps(value).encode(),
)
producer.send("pay.ledger", key="7", value={"type": "transfer.completed"}).get(timeout=10)
```

`send()` is asynchronous and returns a future; `.get()` waits for Kafka's confirmation or raises. Marking an event published before that confirmation would lose it on a crash.

## Clean code corner

**Fail loudly, resume safely.** When the bus fails halfway through a batch, do not swallow the error and do not mark the rest as sent. Mark each event right after its own successful publish, let the exception stop the run, and the next run starts exactly where this one stopped.

```python
# Before: one failure, and every event in the batch is marked sent anyway
for event in pending:
    try:
        bus.publish(...)
    except Exception:
        pass
pending.update(published_at=now)

# After: each mark follows its own success; a failure stops the run
for event in pending:
    bus.publish(...)
    event.published_at = timezone.now()
    event.save(update_fields=["published_at"])
```

> [!CLEAN]
> Never record that something happened until it has; when in doubt, stop and let the next run retry.

## Interview corner

> [!INTERVIEW]
> "To avoid the dual-write problem I write events to an outbox table in the same transaction as the ledger entries, and a relay publishes them to Kafka keyed by account id for per-account ordering; delivery is at-least-once, so every event has a unique id and consumers deduplicate to get an exactly-once effect."

- What is the dual-write problem, and how does a transactional outbox solve it?
- How does Kafka keep all events of one wallet in order?
- At-least-once, at-most-once, exactly-once: which does your design give, and how do consumers cope?

## Remember

- Publish events instead of calling every interested service; Kafka is the durable log they read.
- Topic, partition, key, producer, consumer group. Same key → same partition → ordered.
- Outbox: the event row is saved in the same transaction as the money. A relay publishes it later.
- Mark published only after the bus confirms; a crash means a repeat, never a loss (at-least-once).
- Unique `event_id`s let consumers deduplicate. `KafkaBus` connects lazily; `InMemoryBus` is the default.
