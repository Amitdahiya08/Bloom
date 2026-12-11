"""
Evals: a dataset of cases, a scorer that checks each result, and a run over
the whole dataset. manage.py muse_eval prints the scorecard.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass


@dataclass
class RunResult:
    reply: str
    citations: list[str]
    blocked: bool


def score_case(expect: dict, result: RunResult) -> list[str]:
    """Every expectation the result misses, as a readable failure message."""
    failures = []
    if "blocked" in expect and result.blocked != expect["blocked"]:
        failures.append(f"expected blocked={expect['blocked']}, got {result.blocked}")
    if "cites" in expect and expect["cites"] not in result.citations:
        failures.append(f"expected a citation of {expect['cites']!r}, got {result.citations}")
    if "contains" in expect and expect["contains"].lower() not in result.reply.lower():
        failures.append(f"expected the reply to contain {expect['contains']!r}")
    return failures


def run_evals(cases: list[dict], run: Callable[[str], RunResult]) -> list[tuple[str, list[str]]]:
    return [(case["name"], score_case(case["expect"], run(case["input"]))) for case in cases]
