"""Render results as compact markdown (default) or JSON."""

from __future__ import annotations

from typing import Literal

from .models import Item, RunResult

SNIPPET_MAX = 200
TEXT_ONLY_MAX = 600  # replies and short posts show their text once, at more length
TITLE_FROM_TEXT_MIN = 60  # shorter titles are names ("Notion"), not the start of a post

_UNITS = {
    "points": "points",
    "comments": "comments",
    "stars": "stars",
    "downloads": "downloads",
    "likes": "likes",
    "reviews": "reviews",
    "rating": "★",
    "installs": "installs",
    "votes": "votes",
}


def _clip(text: str, limit: int = SNIPPET_MAX) -> str:
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[:limit].rstrip() + "…"


def _num(v: float) -> str:
    if v == int(v):
        v = int(v)
        if v >= 10_000:
            return f"{v / 1000:.0f}k"
        return str(v)
    return f"{v:.1f}"


def _engagement(item: Item) -> str:
    parts = []
    for key, value in item.engagement.items():
        unit = _UNITS.get(key, key)
        parts.append(f"{_num(value)}{unit}" if unit == "★" else f"{_num(value)} {unit}")
    return ", ".join(parts)


def _line(n: int, item: Item) -> str:
    meta = [item.source]
    if item.author:
        meta.append(item.author)
    if item.published:
        meta.append(item.published.date().isoformat())
    eng = _engagement(item)
    if eng:
        meta.append(eng)
    price = item.extra.get("price")
    if price:
        meta.append(str(price))
    if item.tags:
        meta.append("#" + " #".join(item.tags))
    full = item.extra.get("full_text")
    full = full if isinstance(full, str) and full.strip() else None
    text = " ".join((item.snippet or "").split())
    title = " ".join(item.title.split())
    # A reply or post whose title is just the start of its text: print the text once.
    title_is_text = bool(text and title) and text.startswith(title) and (
        title == text or len(title) >= TITLE_FROM_TEXT_MIN)
    if full and " ".join(full.split()).startswith(title):
        out = f"{n}."  # the full text below says it all
    elif title_is_text and not full:
        out = f"{n}. {_clip(text, TEXT_ONLY_MAX)}"
    else:
        out = f"{n}. **{_clip(item.title, 140)}**"
        if item.snippet and not full:
            out += f" — {_clip(item.snippet)}"
    out += f" ({' · '.join(meta)}) <{item.url}>"
    if full:
        out += "\n\n" + "\n".join(f"   {line}" if line else "" for line in full.strip().splitlines())
        out += "\n"
    return out


def _items(items: list[Item]) -> list[str]:
    return [_line(i, it) for i, it in enumerate(items, 1)] or ["_No results._"]


def render(
    result: RunResult, fmt: Literal["compact", "json"] = "compact", title: str | None = None,
    status_only: bool = False,
) -> str:
    """Markdown (compact) or JSON. status_only: a source report with no result list."""
    if fmt == "json":
        return result.model_dump_json()
    lines: list[str] = []
    if title:
        lines += [f"# {title}", ""]
    if result.sections:
        for name, items in result.sections.items():
            lines += [f"## {name}", *_items(items), ""]
    if result.items or not (result.sections or status_only):
        lines += [*_items(result.items), ""]
    if result.notes:
        lines += [f"- {n}" for n in result.notes] + [""]
    if result.statuses:
        lines.append("Sources:")
        for s in result.statuses:
            entry = f"- {s.source}: {s.status} ({s.count})"
            if s.message:
                entry += f" — {s.message}"
            lines.append(entry)
    return "\n".join(lines).rstrip() + "\n"
