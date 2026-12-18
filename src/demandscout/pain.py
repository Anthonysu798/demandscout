"""Spot pain points: phrases people use when they want something that doesn't exist yet."""

from __future__ import annotations

import re
from typing import Literal

PhraseType = Literal["wish", "looking_for", "would_pay", "alternative_to", "complaint", "low_review"]

TOPIC_MAX = 200

PATTERNS: dict[PhraseType, list[str]] = {
    "wish": [
        r"\bi wish (there was|there were|there's|someone would|it (had|could|would))",
        r"\bwhy (isn'?t|is there no|doesn'?t) (there|anyone|anybody)",
        r"\bsomeone (should|needs to) (build|make)",
    ],
    "looking_for": [
        r"\bis there (an?|any) (app|tool|service|way|site|website|extension|plugin)",
        r"\blooking for (an?|a good|any) (app|tool|service|way|solution)",
        r"\bany recommendations? (for|on)",
        r"\bwhat do you (all )?use (for|to)",
        r"\bhow do you (all )?(track|manage|handle)",
        r"\bwhat (apps?|software|tools?|programs?) (do|did|would|should) (you|people|i)\b",
        r"\b(can|could) (anyone|someone|you) (suggest|recommend)",
        r"\bwhat (\w+ )?(apps?|software|tools?|programs?|services?|platforms?) (are|do|did|is) "
        r"(you|people|everyone|everybody|y'?all|landlords|folks)",
        r"\bwhat (is|are) (everyone|everybody|people|you( guys)?|y'?all|folks) using",
        r"\blooking for (suggestions|recommendations|advice)",
        r"\bhow do (you|people|y'?all|others) (\w+ )?(keep track|track|manage|handle|organi[sz]e)",
        r"\bpoint me in the (right )?direction",
        r"\bhow (do|can|would|should) i (create|make|build|set up|automate)\b",
        r"\b(need|want) help (with|making|creating|building|setting)\b",
        r"\b(i'?m|i am) trying to (make|build|create|figure out|set up)\b",
        r"\bany (good |free )?(apps?|tools?|software|spreadsheets?|templates?) (for|to|that)\b",
        r"\brecommendations?\s*\?",
        r"\bbest\b[^.?!:]{0,60}\b(apps?|tools?|software|programs?|services?|platforms?)\s*\?",
        r"\bwhat\b[^.?!]{0,40}\bdo (you|people|y'?all) (all )?use\b",
        r"\b(must[- ]use|best|favou?rite) (apps?|software|tools?|programs?)\b.*\?",
    ],
    "would_pay": [
        r"\bi(?:'d| would) (happily |gladly |definitely )?pay",
        r"\btake my money",
        r"\bwilling to pay",
    ],
    "alternative_to": [r"\balternatives? (to|for)\b", r"\breplacement for\b"],
    "complaint": [
        r"\b(so|really|super|incredibly) frustrat",
        r"\bhate (that|how|when|it)\b",
        r"\b(doesn'?t|does not|never) work",
        r"\btoo expensive\b",
        r"\b(annoying|painful|tedious) (to|that|when)\b",
        r"\bwaste of (time|money)\b",
        r"\bkilling (me|my)\b",
        r"\b(doesn'?t|does not|won'?t|refuses to|not) (give|giving|provide|providing|send|sending)\b",
        r"\bdriving me (crazy|nuts|insane|mad)\b",
    ],
}

_COMPILED = {k: [re.compile(p, re.IGNORECASE) for p in v] for k, v in PATTERNS.items()}


def classify(text: str, rating: float | None = None) -> PhraseType | None:
    """Return the first matching phrase type; a 1–2 star review counts as low_review."""
    for kind, patterns in _COMPILED.items():
        if any(p.search(text) for p in patterns):
            return kind
    if rating is not None and rating <= 2:
        return "low_review"
    return None


def queries_for(topic: str) -> list[str]:
    topic = " ".join(topic.split())[:TOPIC_MAX]
    return [
        f'"I wish there was" {topic}',
        f'"is there an app" {topic}',
        f'"alternative to" {topic}',
        f'{topic} "would pay"',
    ]


def excerpt(text: str, width: int = 200) -> str:
    """About `width` characters of `text`, centred on the first pain phrase if there is one."""
    text = " ".join(text.split())
    if len(text) <= width:
        return text
    starts = [m.start() for pats in _COMPILED.values() for p in pats if (m := p.search(text))]
    if not starts:
        return text[: width - 1] + "…"
    begin = max(0, min(starts) - width // 4)
    end = begin + width - 2
    return ("…" if begin else "") + text[begin:end].strip() + ("…" if end < len(text) else "")
