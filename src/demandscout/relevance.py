"""Keep results on topic: drop items that share too few meaningful words with the query."""

from __future__ import annotations

import math
import re
from collections.abc import Iterable

from .models import Item

STOPWORDS = frozenset(
    """a an and the for of to in on with without my your our their his her its that this these
    those it is are be been was were by as at from or but not no into onto about over under via
    per i me we you they them he she what who whom which how why when where can could should
    would will do does did done get got make made use using used vs
    people person someone everyone anyone users user thing things way ways best good better
    new simple easy free small big lot lots really very just like
    tool tools turns turning automatically helps lets allows""".split()
)
_WORD = re.compile(r"\w+")


def _tokens(text: str) -> list[str]:
    return [w for w in _WORD.findall(text.lower()) if w != "_"]


def keywords(text: str, limit: int = 6) -> list[str]:
    """Meaningful words of a query, in order, without stopwords or repeats."""
    out: list[str] = []
    for w in _tokens(text):
        if w not in STOPWORDS and w not in out:
            out.append(w)
    return out[:limit] if out else _tokens(text)[:limit]


def _stem(term: str) -> str:
    return term if len(term) < 4 else term[: max(4, len(term) - 2)]


_SUFFIXES = ("ations", "ation", "ings", "ing", "ics", "ed", "es", "s", "e")


def _root(word: str) -> str:
    """The word without one common ending: planning → plan, diabetics → diabet, invoice → invoic."""
    for suffix in _SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= 4:
            word = word[: -len(suffix)]
            break
    if len(word) >= 5 and word[-1] == word[-2] and word[-1] not in "aeiouls":
        word = word[:-1]  # planning → plann → plan
    return word


def _same_root(a: str, b: str) -> bool:
    """Word forms of one root (diabetes/diabetics, plans/planning, invoice/invoicing), but not
    a word that merely starts another (hard/hardware, custom/customer, plant/planning)."""
    ra = _root(a)
    return len(ra) >= 4 and ra == _root(b)


def relevance(item: Item, terms: list[str]) -> float:
    """Share of query terms that appear (by prefix stem) in the item's title or snippet."""
    if not terms:
        return 1.0
    text = f"{item.title} {item.snippet or ''}".lower()
    words = _tokens(text)
    hits = 0
    for t in terms:
        if not t.isascii():  # CJK and similar have no spaces between words: match substrings
            hits += t in text
            continue
        stem = _stem(t)
        if any(w == t or w in (t + "s", t + "es") or (len(t) >= 4 and w.startswith(stem))
               or _same_root(w, t) for w in words):
            hits += 1
    return hits / len(terms)


def filter_relevant(items: Iterable[Item], query: str, min_terms: int | None = None
                    ) -> list[Item]:
    """Keep items matching enough of the query's keywords: 1 of 1–2, else a third and at least 2."""
    terms = keywords(query)
    if not terms:
        return list(items)
    need = min_terms if min_terms is not None else (
        1 if len(terms) <= 2 else max(2, math.ceil(len(terms) / 3)))
    return [i for i in items if round(relevance(i, terms) * len(terms)) >= need]
