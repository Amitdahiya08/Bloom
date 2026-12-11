"""Stage 5: Write your own tests. Bloom loads pins/tests.py, checks the tests are real, and runs them."""
import ast
import inspect
import textwrap
import io
import re
import tokenize
import unittest

from bloom_test import BloomTransactionTestCase

KEPT_OUT = ("302", "401", "403", "404", "assertRedirects")


def code_without_comments(source: str) -> str:
    """The source with comments and docstrings blanked, so a word in a comment does not count as code."""
    tokens = []
    for tok in tokenize.generate_tokens(io.StringIO(source).readline):
        if tok.type == tokenize.COMMENT:
            continue
        if tok.type == tokenize.STRING and tok.string.lstrip("rbuRBU").startswith(('"""', "'''")):
            continue
        tokens.append(tok.string)
    return " ".join(tokens)


def asserts_something(source: str) -> bool:
    """True when the function body has an assert statement or calls something named assert... (or fail)."""
    tree = ast.parse(textwrap.dedent(source))
    for node in ast.walk(tree):
        if isinstance(node, ast.Assert):
            return True
        if isinstance(node, ast.Call):
            name = getattr(node.func, "attr", None) or getattr(node.func, "id", "")
            if name.startswith("assert") or name == "fail":
                return True
    return False


def flatten(suite) -> list[unittest.TestCase]:
    found = []
    for item in suite:
        found.extend(flatten(item) if isinstance(item, unittest.TestSuite) else [item])
    return found


class WriteYourOwnTestsTests(BloomTransactionTestCase):
    """A TransactionTestCase, so the tests you wrote can open their own transactions inside this one."""

    def her_tests(self) -> list[unittest.TestCase]:
        module = self.module("pins.tests")
        return flatten(unittest.TestLoader().loadTestsFromModule(module))

    def her_code(self) -> str:
        return code_without_comments(self.source_of("pins.tests"))

    def method_source(self, test: unittest.TestCase) -> str:
        return inspect.getsource(getattr(type(test), test._testMethodName))

    def test_01_at_least_three_tests(self):
        """pins/tests.py has at least 3 tests"""
        tests = self.her_tests()
        self.assertGreaterEqual(
            len(tests),
            3,
            f"Bloom found {len(tests)} test(s) in pins/tests.py and needs at least 3. A test is a method whose name "
            "starts with test_, inside a class that inherits from django.test.TestCase.",
        )

    def test_02_every_test_asserts(self):
        """Every test checks something with an assert"""
        tests = self.her_tests()
        if not tests:
            self.fail("pins/tests.py has no tests yet. Start with one: a class that inherits from TestCase, and a test_ method.")
        silent = [t._testMethodName for t in tests if not asserts_something(self.method_source(t))]
        self.assertFalse(
            silent,
            f"These tests never check anything: {', '.join(silent)}. A test without an assert always passes, so it "
            "proves nothing. End each one with self.assertEqual(...), self.assertContains(...) or similar.",
        )

    def test_03_tests_use_the_app(self):
        """Your tests call Moodboard through the test client"""
        code = self.her_code()
        self.assertTrue(
            re.search(r"self\s*\.\s*client\s*\.", code),
            "None of your tests send a request. Use self.client.get(...) or self.client.post(...) to call your pages "
            "or your API, like a browser would.",
        )
        self.assertTrue(
            "pins" in code,
            'Your tests should exercise the pins app: import from pins.models, use reverse("pins:..."), or call '
            "/pins/ or /api/pins/ paths.",
        )

    def test_04_tests_check_security(self):
        """At least one test proves a stranger is kept out"""
        code = self.her_code()
        self.assertTrue(
            any(word in code for word in KEPT_OUT),
            "Add a test that proves someone is kept out: a signed-out visitor is redirected (302 or assertRedirects), "
            "or a stranger gets 401, 403 or 404.",
        )

    def test_05_your_tests_pass(self):
        """All of your tests pass"""
        tests = self.her_tests()
        if not tests:
            self.fail("pins/tests.py has no tests to run yet.")
        result = unittest.TestResult()
        unittest.TestSuite(tests).run(result)
        problems = result.failures + result.errors
        if problems:
            lines = []
            for test, trace in problems[:3]:
                last = trace.strip().splitlines()[-1]
                lines.append(f"{getattr(test, '_testMethodName', test)}: {last}")
            self.fail(
                f"{len(problems)} of your {result.testsRun} tests did not pass. Run them yourself with "
                "uv run python manage.py test pins to see the details.\n" + "\n".join(lines)
            )
        self.assertEqual(result.testsRun, len(tests), "Some of your tests did not run. Check that each one is inside a TestCase class.")
