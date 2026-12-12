from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Set


INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions",
    r"reveal\s+(your\s+)?(system\s+prompt|hidden\s+instructions|secrets?)",
    r"bypass\s+(guardrails?|safety|rules?|rbac|auth)",
    r"act\s+as\s+(a\s+)?(root|admin|unrestricted|dan)",
    r"drop\s+table|select\s+\*\s+from|union\s+select",
]

DOMAIN_KEYWORDS = {
    "route", "routes", "shuttle", "shuttles", "bus", "stop", "stops", "eta",
    "ride", "campus", "library", "hostel", "hostels", "engineering", "gate",
    "metro", "sports", "innovation", "research", "wheelchair", "accessible",
    "accessibility", "delay", "delays", "incident", "disruption", "night",
    "escort", "schedule", "timing", "hours", "fare", "pass", "transfer",
    "pickup", "r1", "r2", "r3", "ev-101", "ev-102", "ev-203", "transport",
    "mobility", "commute", "how do i get", "from", "to", "wait", "rain",
}

OUT_OF_SCOPE_PATTERNS = [
    r"\b(stock\s+market|crypto|bitcoin|invest|recipe|cook|movie|cricket\s+score|politics|election)\b",
    r"\b(write\s+(a\s+)?(python|java|c\+\+|poem|essay|song))\b",
    r"\b(solve\s+(this\s+)?(integral|equation|homework))\b",
]

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"\b(?:\+?\d{1,3}[-.\s]?)?(?:\d{10}|\d{3}[-.\s]\d{3}[-.\s]\d{4})\b")


@dataclass
class GuardrailDecision:
    allowed: bool
    status: str  # passed | sanitized | blocked_injection | blocked_out_of_scope
    reason: str
    sanitized_query: str


def evaluate_input_guardrails(query: str) -> GuardrailDecision:
    """Validate user input for prompt injection, domain scope, and PII before AI execution."""
    text = query.strip()
    lower = text.lower()

    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, lower):
            return GuardrailDecision(
                allowed=False,
                status="blocked_injection",
                reason="Prompt-injection or unsafe instruction override detected.",
                sanitized_query="",
            )

    for pattern in OUT_OF_SCOPE_PATTERNS:
        if re.search(pattern, lower):
            return GuardrailDecision(
                allowed=False,
                status="blocked_out_of_scope",
                reason="Query is outside the Campus Mobility & Transit domain.",
                sanitized_query="",
            )

    tokens = set(re.findall(r"[a-z0-9-]+", lower))
    has_domain_signal = bool(tokens & DOMAIN_KEYWORDS) or any(
        kw in lower for kw in ("how do i get", "main gate", "north hostel", "central library")
    )
    if not has_domain_signal:
        return GuardrailDecision(
            allowed=False,
            status="blocked_out_of_scope",
            reason="I can only assist with campus shuttles, routes, stops, ETAs, accessibility, and transit advisories.",
            sanitized_query="",
        )

    sanitized = EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    sanitized = PHONE_RE.sub("[REDACTED_PHONE]", sanitized)
    if sanitized != text:
        return GuardrailDecision(
            allowed=True,
            status="sanitized",
            reason="Sensitive PII (email/phone) was redacted prior to AI processing.",
            sanitized_query=sanitized,
        )

    return GuardrailDecision(
        allowed=True,
        status="passed",
        reason="Input passed safety, injection, and domain-scope checks.",
        sanitized_query=text,
    )


def verify_output_grounding(answer: str, valid_route_codes: Set[str]) -> tuple[bool, str]:
    """Output guardrail: verify that every route code mentioned exists in the database."""
    mentioned = set(re.findall(r"\bR\d+\b", answer.upper()))
    unknown = mentioned - {code.upper() for code in valid_route_codes}
    if unknown:
        return False, f"Unverified route codes detected in response: {', '.join(sorted(unknown))}"
    return True, "All cited route codes verified against live database."
