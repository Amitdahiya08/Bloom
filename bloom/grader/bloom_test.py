"""
Helpers for Bloom stage tests. Every stage's test_stage.py imports from here:

    from bloom_test import BloomTestCase

Rules for test authors (see docs/CONTENT-GUIDE.md):
  * Never import the learner's modules at the top of a test file. Use
    self.model(...), self.module(...) or self.attr(...) inside a test, so a
    missing file fails one test with a kind message instead of crashing all.
  * Every test method has a one-line docstring: it is the title the learner sees.
  * Every assertion carries a beginner-friendly message saying what was
    expected, what happened and what to check.
"""
from __future__ import annotations

import importlib
import json
from typing import Any

from django.apps import apps
from django.conf import settings
from django.test import TestCase, TransactionTestCase  # noqa: F401  (re-exported)
from django.urls import NoReverseMatch, Resolver404, resolve, reverse


class BloomHelpers:
    """Friendly helpers shared by BloomTestCase and BloomTransactionTestCase."""

    longMessage = False
    maxDiff = 2000

    # ---- discovering the learner's code -------------------------------------------------

    def require_app(self, app_label: str) -> None:
        """Fail kindly unless the app is in INSTALLED_APPS."""
        if not apps.is_installed(app_label) and app_label not in settings.INSTALLED_APPS:
            self.fail(
                f'The app "{app_label}" is not switched on yet. Open studio/settings.py and add '
                f'"{app_label}", to the INSTALLED_APPS list (below the line that says '
                f'"Your apps go below this line").'
            )

    def model(self, app_label: str, model_name: str):
        """Return the learner's model class, or fail with a hint."""
        self.require_app(app_label)
        try:
            return apps.get_model(app_label, model_name)
        except LookupError:
            self.fail(
                f'Bloom could not find a model called {model_name} in {app_label}/models.py. '
                f'Check the class name is spelled exactly "{model_name}" and that it inherits '
                f"from models.Model."
            )

    def module(self, dotted: str):
        """Import one of the learner's modules (e.g. "diary.services"), or fail with a hint."""
        try:
            return importlib.import_module(dotted)
        except ModuleNotFoundError as exc:
            path = dotted.replace(".", "/") + ".py"
            if exc.name and dotted.startswith(exc.name.split(".")[0]) and exc.name in dotted:
                self.fail(f"Bloom could not find the file {path}. Create it (the brief says what goes in it).")
            raise

    def attr(self, dotted_module: str, name: str):
        """Return a function or class from the learner's module, or fail with a hint."""
        mod = self.module(dotted_module)
        if not hasattr(mod, name):
            path = dotted_module.replace(".", "/") + ".py"
            self.fail(f"{path} has no {name} yet. Add it with exactly that name.")
        return getattr(mod, name)

    def field_names(self, model) -> set[str]:
        return {f.name for f in model._meta.get_fields()}

    def require_fields(self, model, *names: str) -> None:
        have = self.field_names(model)
        missing = [n for n in names if n not in have]
        if missing:
            self.fail(
                f"The {model.__name__} model is missing the field(s): {', '.join(missing)}. "
                f"It has: {', '.join(sorted(have)) or 'nothing yet'}."
            )

    # ---- URLs and requests --------------------------------------------------------------

    def url(self, name: str, *args, **kwargs) -> str:
        """reverse() with a friendly failure when the URL name does not exist."""
        try:
            return reverse(name, args=args or None, kwargs=kwargs or None)
        except NoReverseMatch:
            self.fail(
                f'Bloom looked for a URL named "{name}" and did not find it. In your app\'s urls.py, '
                f'give the path name="{name.split(":")[-1]}", and check app_name and the include() '
                f"line in studio/urls.py."
            )

    def require_path(self, path: str) -> None:
        try:
            resolve(path)
        except Resolver404:
            self.fail(
                f"Nothing answers at {path} yet. Add a path() for it in your app's urls.py and make "
                f"sure studio/urls.py includes your app's urls."
            )

    def assert_status(self, response, expected: int, what: str = "") -> None:
        if response.status_code != expected:
            where = f" for {what}" if what else ""
            extra = ""
            if response.status_code == 404:
                extra = " 404 means Django found no URL or no object: check urls.py and the id you look up."
            elif response.status_code == 500:
                extra = " 500 means your code raised an error: run your site and open the page to see it."
            elif response.status_code == 405:
                extra = " 405 means this URL does not accept that method (GET/POST/...)."
            elif response.status_code == 403:
                extra = " 403 means forbidden: check permissions or the CSRF token."
            self.fail(f"Expected status {expected}{where}, but got {response.status_code}.{extra}")

    def json_body(self, response) -> Any:
        try:
            return json.loads(response.content.decode() or "null")
        except ValueError:
            self.fail(
                "Expected a JSON response, but the body is not JSON. Return JsonResponse(...) "
                "(or a DRF Response) instead of HttpResponse/render."
            )

    def assert_contains_text(self, response, text: str, what: str = "the page") -> None:
        body = response.content.decode(errors="replace")
        if text not in body:
            self.fail(f'Expected {what} to show "{text}", but it does not.')

    def source_of(self, dotted_module: str) -> str:
        """The text of one of the learner's files, for code-quality checks."""
        import inspect

        return inspect.getsource(self.module(dotted_module))


class BloomTestCase(BloomHelpers, TestCase):
    """Default base class: each test runs inside a transaction that is rolled back."""


class BloomTransactionTestCase(BloomHelpers, TransactionTestCase):
    """For tests that need real commits (transaction.atomic, on_commit, IntegrityError recovery)."""
