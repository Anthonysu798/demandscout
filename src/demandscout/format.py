"""Render results as compact markdown (default) or JSON."""

from __future__ import annotations

from typing import Literal

from .models import Item, RunResult

SNIPPET_MAX = 200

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
    out = f"{n}. **{_clip(item.title, 140)}**"
    if item.snippet:
        out += f" — {_clip(item.snippet)}"
    out += f" ({' · '.join(meta)}) <{item.url}>"
    full = item.extra.get("full_text")
    if isinstance(full, str) and full.strip():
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
