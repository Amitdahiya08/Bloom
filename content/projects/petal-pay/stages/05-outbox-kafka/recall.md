## Remember

- Events decouple teams: money code publishes "transfer.completed", every interested team consumes it.
- **Kafka**: a durable, partitioned log. Topic, partition, key (same key → same partition → ordered), producer, consumer group (each group reads every message).
- **Dual-write problem**: a database commit and a broker publish cannot be one transaction.
- **Transactional outbox**: save the event row in the same transaction as the money; a relay publishes it later.
- Mark `published_at` only after the bus confirms. Crashes cause repeats, not losses: **at-least-once**.
- A unique `event_id` lets consumers deduplicate: an **exactly-once effect**.
- `KafkaBus` imports kafka-python and creates the producer lazily; `InMemoryBus` is the default and the test double.

## Interview questions

<details><summary>What is the transactional outbox pattern?</summary>

Instead of writing to the database and publishing to a broker separately (which can half-fail), the service writes the business change and an "event to publish" row in one local database transaction. A relay process (polling the table, or reading the database's change log) publishes outbox rows to the broker and marks them sent. The event exists if and only if the change committed, and delivery is at-least-once.
</details>

<details><summary>How do partitions and keys give you ordering in Kafka?</summary>

A topic is split into partitions, each an ordered, append-only log. The producer hashes the message key to choose a partition, so every message with the same key goes to the same partition and is read in order. There is no ordering across partitions, so you key by the thing whose order matters, such as the account id.
</details>

<details><summary>What is a consumer group?</summary>

A set of consumers that share the work of reading a topic: each partition is read by one consumer in the group, and each message is processed once per group. Different groups (notifications, analytics) each receive every message independently. Adding consumers to a group spreads partitions across them, up to one consumer per partition.
</details>

<details><summary>Your relay can publish an event twice. How do consumers stay correct?</summary>

They are idempotent: each event has a unique id, and a consumer records processed ids (often in the same transaction as its own side effect) and skips ids it has seen. Some effects are naturally idempotent, like "set status to paid". Together, at-least-once delivery plus idempotent consumers give an exactly-once effect.
</details>

## Traps

- Publishing to Kafka inside the request after commit, and calling that "reliable".
- Marking a whole batch published before (or regardless of) each publish succeeding.
- Creating the `KafkaProducer` at import time or in `__init__`, so nothing starts without a broker.
- Forgetting the event id, so consumers cannot tell a repeat from a new event.
