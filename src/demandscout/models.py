"""Data shapes shared by every source and tool."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, Field


class Capability(StrEnum):
    TRENDING = "trending"
    SEARCH = "search"
    PAIN = "pain"
    COMPETITORS = "competitors"
    COMMUNITY = "community"


Window = Literal["day", "week", "month"]
Via = Literal["api", "feed", "page", "search"]
Status = Literal[
    "ok", "empty", "error", "timeout", "needs_setup", "rate_limited", "blocked", "stale",
    "unchecked",
]


def _now() -> datetime:
    return datetime.now(UTC)


class Item(BaseModel):
    """One result from one source: a post, product, app, repo, paper or community."""

    title: str
    url: str
    source: str
    via: Via
    fetched_at: datetime = Field(default_factory=_now)
    published: datetime | None = None
    snippet: str | None = None
    author: str | None = None
    engagement: dict[str, float] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)
    extra: dict[str, Any] = Field(default_factory=dict)


class SourceStatus(BaseModel):
    """How one source did in one call."""

    source: str
    status: Status
    count: int = 0
    ms: int = 0
    message: str | None = None


class RunResult(BaseModel):
    """What a tool returns: items (or sections of items) plus per-source status."""

    items: list[Item] = Field(default_factory=list)
    statuses: list[SourceStatus] = Field(default_factory=list)
    sections: dict[str, list[Item]] = Field(default_factory=dict)
    notes: list[str] = Field(default_factory=list)
