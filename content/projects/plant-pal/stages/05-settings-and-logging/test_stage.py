"""Stage 5: Settings, secrets and logging. Settings read environment variables, and Plant Pal logs instead of printing."""
import importlib.util
import io
import os
import runpy
import tokenize
from datetime import date
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.cache import cache

from bloom_test import BloomTestCase

ENV_NAMES = ("DJANGO_SECRET_KEY", "DJANGO_DEBUG", "PLANTS_STATS_CACHE_SECONDS", "PLANTS_LOG_LEVEL")


class SettingsAndLoggingTests(BloomTestCase):
    def setUp(self):
        cache.clear()

    def load_settings(self, env: dict[str, str]) -> dict:
        """Run studio/settings.py again as if the computer had exactly these Plant Pal variables set."""
        path = importlib.util.find_spec("studio.settings").origin
        clean = {k: v for k, v in os.environ.items() if k not in ENV_NAMES}
        clean.update(env)
        with mock.patch.dict(os.environ, clean, clear=True):
            try:
                return runpy.run_path(path)
            except Exception as exc:  # noqa: BLE001
                self.fail(f"studio/settings.py crashed when read with {env or 'no variables set'}: {type(exc).__name__}: {exc}")

    def make_plant(self, name: str = "Monty"):
        Room = self.model("plants", "Room")
        Plant = self.model("plants", "Plant")
        return Plant.objects.create(name=name, kind="tropical", room=Room.objects.create(name=f"{name}'s room"))

    def test_01_settings_read_environment(self):
        """SECRET_KEY, DEBUG and PLANTS_STATS_CACHE_SECONDS come from environment variables"""
        values = self.load_settings(
            {"DJANGO_SECRET_KEY": "s3cret-from-env", "DJANGO_DEBUG": "0", "PLANTS_STATS_CACHE_SECONDS": "5"}
        )
        self.assertEqual(
            values.get("SECRET_KEY"),
            "s3cret-from-env",
            'With DJANGO_SECRET_KEY set, SECRET_KEY should be its value. Use os.environ.get("DJANGO_SECRET_KEY", ...).',
        )
        self.assertIs(
            values.get("DEBUG"),
            False,
            f'With DJANGO_DEBUG=0, DEBUG should be False, but it was {values.get("DEBUG")!r}. '
            'Try DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1".',
        )
        self.assertEqual(
            values.get("PLANTS_STATS_CACHE_SECONDS"),
            5,
            "With PLANTS_STATS_CACHE_SECONDS=5, the setting should be the number 5 (environment values are "
            f'text, so wrap it in int(...)). It was {values.get("PLANTS_STATS_CACHE_SECONDS")!r}.',
        )

    def test_02_local_defaults(self):
        """With no variables set, your studio still runs locally (DEBUG on, cache 60 seconds)"""
        values = self.load_settings({})
        self.assertIs(values.get("DEBUG"), True, "With no DJANGO_DEBUG set, DEBUG should default to True on your machine.")
        self.assertTrue(values.get("SECRET_KEY"), "With no DJANGO_SECRET_KEY set, SECRET_KEY needs a local default.")
        self.assertEqual(
            values.get("PLANTS_STATS_CACHE_SECONDS"),
            60,
            f'PLANTS_STATS_CACHE_SECONDS should default to 60, but it was {values.get("PLANTS_STATS_CACHE_SECONDS")!r}.',
        )

    def test_03_logging_configured(self):
        """settings.LOGGING configures a "plants" logger"""
        logging_config = getattr(settings, "LOGGING", None) or {}
        loggers = logging_config.get("loggers", {})
        if "plants" not in loggers:
            self.fail(
                'Add a LOGGING dict to studio/settings.py with a "plants" entry under "loggers" '
                f"(see the brief). Loggers configured now: {list(loggers) or 'none'}."
            )

    def test_04_reminders_are_logged(self):
        """create_water_reminders() logs one INFO line per reminder, naming the plant"""
        create = self.attr("plants.services", "create_water_reminders")
        self.make_plant("Monty")
        try:
            with self.assertLogs("plants", level="INFO") as logs:
                create(date(2026, 6, 10))
        except AssertionError:
            self.fail(
                "create_water_reminders() logged nothing. In plants/services.py add "
                "logger = logging.getLogger(__name__) and call logger.info(...) for each reminder you create."
            )
        if not any("Monty" in line for line in logs.output):
            self.fail(f"The log line should name the plant (Monty). Logged: {logs.output}")

    def test_05_watering_is_logged(self):
        """water_plant() logs an INFO line naming the plant"""
        water_plant = self.attr("plants.services", "water_plant")
        plant = self.make_plant("Fernanda")
        try:
            with self.assertLogs("plants", level="INFO") as logs:
                water_plant(plant, on=date(2026, 6, 10), amount_ml=200)
        except AssertionError:
            self.fail("water_plant() logged nothing. Add a logger.info(...) line after saving the watering.")
        if not any("Fernanda" in line for line in logs.output):
            self.fail(f"The log line should name the plant (Fernanda). Logged: {logs.output}")

    def test_06_no_print(self):
        """Plant Pal's code uses logging, not print()"""
        package_dir = Path(self.module("plants").__file__).parent
        offenders = []
        for path in sorted(package_dir.rglob("*.py")):
            if "migrations" in path.parts or path.name.startswith("test"):
                continue
            text = path.read_text(encoding="utf-8")
            tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
            for tok, nxt in zip(tokens, tokens[1:]):
                if tok.type == tokenize.NAME and tok.string == "print" and nxt.string == "(":
                    offenders.append(f"{path.relative_to(package_dir.parent).as_posix()} line {tok.start[0]}")
        if offenders:
            self.fail(
                "Found print() in: " + ", ".join(offenders) + ". Use logger.info(...) in app code, and "
                "self.stdout.write(...) inside management commands."
            )
