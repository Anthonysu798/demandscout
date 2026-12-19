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
        r"^\[(feature|feat|feature request|enhancement)\]",
        r"\bfeature request\b",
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
        r"\bwhat\b[^.?!]{0,40}\bdo (you|people|y'?all) (all )?(use|have|recommend|follow)\b",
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
        r"\b(driving|making|drives|makes) me (crazy|nuts|insane|mad)\b",
        r"\bfed up\b",
    ],
}

# Broad phrasings: people asking how, wanting a feature, or venting. Checked only after the
# specific patterns above and a low star rating, so "I'd pay… how do I find one?" stays
# would_pay and a 1-star review that asks a question stays low_review.
BROAD: dict[PhraseType, list[str]] = {
    "wish": [
        r"\bplease (add|support) (an? |the )?(option|feature|way|setting|mode|button|"
        r"integration|support|ability|something|dark mode|export)",
        r"\bplease consider adding\b",
        r"\bit would be (great|nice|awesome|amazing|helpful) if\b",
        r"\b(i'?d|i would) love (it if|to see (a|an|more|some|support|the option|it)\b)",
    ],
    "looking_for": [
        r"\bhow (can|do|should|would) (i|we) (?!help you)[^.?!]{0,80}\?",
        r"\bhow do (you|people|y'?all|others)\b[^.?!]{0,80}\?",
        r"^best way to\b",
        r"\bwhat'?s the (best|easiest|simplest) way to\b",
        r"\b(need|want|looking for) (some |any )?(advice|tips|suggestions|pointers)\b",
        r"\bany (tips|advice|ideas|suggestions|pointers)\b[^.!?]{0,40}"
        r"(\?|would be (great|appreciated|helpful|welcome))",
        r"\basking for (help|advice|suggestions|recommendations|tips)\b",
        r"(^|[.!?]\s+|\b(any|a)\s+)(good|recommended|decent) (?!alternatives?\b|luck\b)"
        r"[^.?!]{0,50}\bfor\b[^.?!]{0,40}\?",
    ],
    "complaint": [
        r"\b(so{2,}|(it'?s|is|are|was|were|been) (so|really|super|very|incredibly|extremely)) "
        r"(hard|difficult|slow|painful|annoying|confusing|tedious|clunky)\b",
        r"\b(i'?m|i am|i|we|we'?re|been) struggl(e|es|ed|ing) (to|with)\b",
        r"(^|\b(i'?m|i am|i was|we'?re|we were|so|getting|got) )(sick|tired) of\b",
        r"\b(is|was|been|it'?s) (a |an absolute |a total |such a )?nightmare\b",
    ],
}

_COMPILED = {k: [re.compile(p, re.IGNORECASE) for p in v] for k, v in PATTERNS.items()}
_BROAD = {k: [re.compile(p, re.IGNORECASE) for p in v] for k, v in BROAD.items()}


def _first(text: str, rating: float | None = None) -> tuple[PhraseType | None, int | None]:
    """The phrase type that decides `text`, and where its phrase starts (None for a rating)."""
    for groups in (_COMPILED, None, _BROAD):
        if groups is None:
            if rating is not None and rating <= 2:
                return "low_review", None
            continue
        for kind, patterns in groups.items():
            for p in patterns:
                if m := p.search(text):
                    return kind, m.start()
    return None, None


def classify(text: str, rating: float | None = None) -> PhraseType | None:
    """The phrase type of `text`: specific phrases first, then a 1–2 star rating
    (low_review), then broad questions, requests and complaints."""
    return _first(text, rating)[0]


def queries_for(topic: str) -> list[str]:
    topic = " ".join(topic.split())[:TOPIC_MAX]
    return [
        f'"I wish there was" {topic}',
        f'"is there an app" {topic}',
        f'"alternative to" {topic}',
        f'{topic} "would pay"',
    ]


def excerpt(text: str, width: int = 200) -> str:
    """About `width` characters of `text`, centred on the phrase that decides its tag."""
    text = " ".join(text.split())
    if len(text) <= width:
        return text
    at = _first(text)[1]
    if at is None:
        return text[: width - 1] + "…"
    begin = max(0, at - width // 4)
    end = begin + width - 2
    return ("…" if begin else "") + text[begin:end].strip() + ("…" if end < len(text) else "")
