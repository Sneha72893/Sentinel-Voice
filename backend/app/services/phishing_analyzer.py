"""
Vishing / social-engineering keyword analyzer.

Scans a transcript (or falls back to a keyword-only pass) for phrases
commonly used in voice-phishing attacks: urgency, authority impersonation,
credential harvesting, financial pressure, and secrecy requests.
"""

from __future__ import annotations

import re
from typing import List, Tuple

from app.models.schemas import PhishingFlag


# (pattern, category, risk, display_keyword)
# Patterns are case-insensitive; \b used where useful.
VISHING_PATTERNS: List[Tuple[str, str, str, str]] = [
    # Urgency
    (r"\burgent\b", "urgency", "high", "urgent"),
    (r"\bimmediately\b", "urgency", "high", "immediately"),
    (r"\bact\s+now\b", "urgency", "high", "act now"),
    (r"\bwithin\s+\d+\s+(minutes?|hours?)\b", "urgency", "high", "time pressure"),
    (r"\bexpir(e|es|ing|ed)\b", "urgency", "medium", "expire"),
    (r"\blast\s+chance\b", "urgency", "high", "last chance"),
    (r"\bdo\s+not\s+hang\s+up\b", "urgency", "critical", "do not hang up"),
    (r"\bstay\s+on\s+the\s+line\b", "urgency", "critical", "stay on the line"),
    # Authority / impersonation
    (r"\birs\b", "authority", "critical", "IRS"),
    (r"\bsocial\s+security\b", "authority", "critical", "social security"),
    (r"\bmicrosoft\s+support\b", "authority", "critical", "Microsoft support"),
    (r"\bapple\s+support\b", "authority", "high", "Apple support"),
    (r"\bbank\s+(security|fraud|support)\b", "authority", "critical", "bank security"),
    (r"\bfederal\s+(agent|bureau|reserve)\b", "authority", "critical", "federal agent"),
    (r"\bpolice\b", "authority", "high", "police"),
    (r"\bwarrant\b", "authority", "critical", "warrant"),
    (r"\blegal\s+action\b", "authority", "high", "legal action"),
    # Credential harvesting
    (r"\bverify\s+your\s+identity\b", "credentials", "critical", "verify your identity"),
    (r"\bconfirm\s+your\s+(identity|account|ssn)\b", "credentials", "critical", "confirm your identity"),
    (r"\bpassword\b", "credentials", "critical", "password"),
    (r"\bpin\s*(number|code)?\b", "credentials", "critical", "PIN"),
    (r"\botp\b", "credentials", "critical", "OTP"),
    (r"\bone[-\s]?time\s+(passcode|password|code)\b", "credentials", "critical", "one-time code"),
    (r"\bsecurity\s+code\b", "credentials", "high", "security code"),
    (r"\bsocial\s+security\s+number\b", "credentials", "critical", "SSN"),
    (r"\bdate\s+of\s+birth\b", "credentials", "high", "date of birth"),
    (r"\bmother'?s\s+maiden\b", "credentials", "critical", "mother's maiden name"),
    # Financial
    (r"\bbank\s+account\b", "financial", "high", "bank account"),
    (r"\baccount\s+(number|details|will\s+be\s+(locked|suspended|closed))\b", "financial", "critical", "account threat"),
    (r"\bwired?\s+(money|funds?|transfer)\b", "financial", "critical", "wire transfer"),
    (r"\bgift\s+card\b", "financial", "critical", "gift card"),
    (r"\bcrypto(currency)?\b", "financial", "high", "crypto"),
    (r"\brefund\b", "financial", "medium", "refund"),
    (r"\bunusual\s+activit(y|ies)\b", "financial", "high", "unusual activity"),
    (r"\bsuspicious\s+transaction\b", "financial", "high", "suspicious transaction"),
    (r"\bcredit\s+card\b", "financial", "high", "credit card"),
    (r"\bcvv\b", "financial", "critical", "CVV"),
    # Secrecy / isolation
    (r"\bkeep\s+this\s+(confidential|secret|between\s+us)\b", "secrecy", "critical", "keep confidential"),
    (r"\bdon'?t\s+tell\b", "secrecy", "high", "don't tell"),
    (r"\bremote\s+(access|desktop|session)\b", "secrecy", "critical", "remote access"),
    (r"\binstall\s+(this|our)\s+(app|software|tool)\b", "secrecy", "critical", "install software"),
]

RISK_WEIGHT = {"low": 8, "medium": 18, "high": 28, "critical": 40}


def analyze_transcript(transcript: str | None) -> Tuple[List[PhishingFlag], float]:
    """
    Return (flags, risk_score_0_100) for a free-text transcript.
    Empty / missing transcript → no flags, score 0.
    """
    if not transcript or not transcript.strip():
        return [], 0.0

    text = transcript.strip()
    lower = text.lower()
    flags: List[PhishingFlag] = []
    seen = set()

    for pattern, category, risk, display in VISHING_PATTERNS:
        for match in re.finditer(pattern, lower, flags=re.IGNORECASE):
            key = (display, match.start())
            if display in seen:
                continue
            seen.add(display)
            # Pull a short context window from original casing
            start = max(0, match.start() - 40)
            end = min(len(text), match.end() + 40)
            snippet = text[start:end].strip()
            if start > 0:
                snippet = "…" + snippet
            if end < len(text):
                snippet = snippet + "…"
            flags.append(
                PhishingFlag(
                    keyword=display,
                    category=category,
                    context=snippet,
                    risk=risk,
                )
            )

    # Aggregate risk (diminishing returns for many hits)
    raw = sum(RISK_WEIGHT.get(f.risk, 10) for f in flags)
    score = min(100.0, raw * (1.0 if len(flags) <= 3 else 0.85))
    # Sort critical first
    order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    flags.sort(key=lambda f: order.get(f.risk, 9))
    return flags, round(score, 1)
