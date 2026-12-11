"""Streaks, daily goals, comeback and time-of-day charms, driven by the fake clock."""
from __future__ import annotations


def test_streak_goal_and_comeback(client, ready, clock):
    s = client.get("/api/state").json()
    assert s["streak"] == {"current": 1, "best": 1, "shields": 0, "today_done": True}
    assert s["today"] == {"xp": 80, "goal": 60, "met": True}
    assert s["comeback"] is False and s["warmup"] is None

    client.post("/api/projects/alpha-app/start")
    clock.advance(days=1)
    s = client.get("/api/state").json()
    assert s["streak"]["current"] == 1 and s["streak"]["today_done"] is False and s["today"]["xp"] == 0
    r = client.post("/api/projects/alpha-app/stages/01-hello/lesson-done").json()
    assert r["streak"] == {"current": 2, "best": 2, "shields": 0}
    assert r["goal_met_now"] is False
    r = client.post("/api/projects/alpha-app/stages/01-hello/run").json()["reward"]
    assert r["goal_met_now"] is True  # 20 + 150 crosses 60 now

    clock.advance(days=4)
    s = client.get("/api/state").json()
    assert s["comeback"] is True and s["streak"]["current"] == 0 and s["streak"]["best"] == 2
    assert s["warmup"] == {"project": "alpha-app", "stage": "01-hello", "name": "Hello alpha", "label": "5-minute warm-up: Hello alpha recall notes"}
    r = client.post("/api/projects/alpha-app/stages/01-hello/recall-done").json()
    assert "comeback-queen" in [b["key"] for b in r["badges"]]
    assert client.get("/api/state").json()["comeback"] is False


def test_night_owl_and_early_bird(client, ready, clock):
    client.post("/api/projects/alpha-app/start")
    clock.now = clock.now.replace(hour=23)
    r = client.post("/api/projects/alpha-app/stages/01-hello/lesson-done").json()
    assert "night-owl" in [b["key"] for b in r["badges"]]
    clock.advance(hours=7)  # 06:00 next day
    r = client.post("/api/projects/alpha-app/stages/01-hello/recall-done").json()
    assert "early-bird" in [b["key"] for b in r["badges"]]


def test_quiz_whiz_needs_ten_in_a_row(client, ready, engine):
    from bloom import rewards as R

    assert R.QUIZ_WHIZ_RUN == 10
    client.post("/api/projects/alpha-app/start")
    r = client.post("/api/projects/alpha-app/stages/01-hello/quiz", json={"index": 0, "answer": 1}).json()
    assert r["reward"]["badges"] == []
    for _ in range(9):
        engine.store.add_event(engine.now(), "quiz", 5, "alpha-app", "x", {"correct": True})
    r = client.post("/api/projects/alpha-app/stages/01-hello/lesson-done").json()
    assert "quiz-whiz" in [b["key"] for b in r["badges"]]


def test_schema_version(engine):
    from bloom.progress import MIGRATIONS, Store

    assert engine.store.schema_version == len(MIGRATIONS)
    again = Store(engine.store.path)  # reopening is a no-op migration
    assert again.schema_version == len(MIGRATIONS)
    again.close()
