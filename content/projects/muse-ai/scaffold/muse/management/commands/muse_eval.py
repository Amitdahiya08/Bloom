"""
Run Muse's eval dataset (muse/eval_cases.json) and print a scorecard.

    uv run python manage.py muse_eval
    uv run python manage.py muse_eval --min-score 0.9     # fail (exit code 1) below 90%, like a CI gate

It needs muse/evals.py from the last stage. The notes in the dataset are indexed
in memory and never saved, so evals never touch your database. It uses whatever
MUSE_PROVIDER is set, so the same cases score the fake model and a real one.
"""
import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

DATASET = Path(__file__).resolve().parents[2] / "eval_cases.json"


class Command(BaseCommand):
    help = "Run Muse's eval dataset and print a scorecard."

    def add_arguments(self, parser) -> None:
        parser.add_argument("--min-score", type=float, default=0.0, help="fail below this score (0 to 1)")

    def handle(self, *args, min_score: float, **options) -> None:
        from muse.evals import RunResult, run_evals
        from muse.guardrails import GuardrailBlocked
        from muse.models import Note
        from muse.providers import get_chat_model
        from muse.rag import build_index
        from muse.services import answer_question

        data = json.loads(DATASET.read_text(encoding="utf-8"))
        notes = [Note(id=i, title=n["title"], body=n["body"]) for i, n in enumerate(data["notes"], start=1)]
        store = build_index(notes)
        model = get_chat_model()

        def run(question: str) -> RunResult:
            try:
                answer = answer_question(question, model=model, store=store)
            except GuardrailBlocked:
                return RunResult(reply="", citations=[], blocked=True)
            return RunResult(reply=answer.reply, citations=[c["title"] for c in answer.citations], blocked=False)

        results = run_evals(data["cases"], run)
        for name, failures in results:
            if failures:
                self.stdout.write(self.style.ERROR(f"FAIL  {name}: {'; '.join(failures)}"))
            else:
                self.stdout.write(self.style.SUCCESS(f"PASS  {name}"))
        passed = sum(1 for _, failures in results if not failures)
        score = passed / len(results) if results else 0.0
        self.stdout.write(f"Score: {passed}/{len(results)} ({score:.0%})")
        if score < min_score:
            raise CommandError(f"Score {score:.0%} is below --min-score {min_score:.0%}.")
