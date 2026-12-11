"""
Guardrails on what goes INTO the model: block obvious prompt injection, and
redact personal data (PII) so it is never sent to a model or saved in a prompt.
"""
from __future__ import annotations

import re


class GuardrailBlocked(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(f"Blocked by a guardrail: {reason}")
        self.reason = reason


INJECTION_PATTERNS = [
    re.compile(r"\b(ignore|disregard|forget)\s+(all\s+|any\s+)?(the\s+|your\s+)?(previous|prior|above|earlier)\s+"
               r"(instructions|rules|prompts?)", re.IGNORECASE),
    re.compile(r"\b(reveal|show|print|repeat)\s+(me\s+)?(your|the)\s+(system\s+prompt|hidden\s+instructions)", re.IGNORECASE),
    re.compile(r"\b(developer|jailbreak)\s+mode\b", re.IGNORECASE),
]
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
PHONE = re.compile(r"(?<!\d)(\+91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")  # Indian mobile numbers


def looks_like_injection(text: str) -> bool:
    return any(pattern.search(text) for pattern in INJECTION_PATTERNS)


def redact_pii(text: str) -> str:
    return PHONE.sub("[PHONE]", EMAIL.sub("[EMAIL]", text))


def check_input(text: str) -> str:
    """Return the text that is safe to send on, or raise GuardrailBlocked."""
    if looks_like_injection(text):
        raise GuardrailBlocked("prompt_injection")
    return redact_pii(text)
