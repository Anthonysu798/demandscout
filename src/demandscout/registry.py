"""The Source interface and the parallel runner every tool goes through."""

from __future__ import annotations

import asyncio
import json
import time
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, ClassVar

from pydantic import ValidationError

from .cache import Store
from .config import Settings
from .http import Blocked, Http, RateLimited
from .models import Capability, Item, RunResult, SourceStatus, Window


@dataclass(frozen=True)
class Context:
    settings: Settings
    http: Http
    store: Store


class NeedsSetup(Exception):
    """The source needs a key or setup; the message says what to configure."""


OP_CAPABILITY = {
    "trending": Capability.TRENDING,
    "search": Capability.SEARCH,
    "pain": Capability.PAIN,
    "competitors": Capability.COMPETITORS,
    "communities": Capability.COMMUNITY,
}


class Source:
    name: ClassVar[str]
    title: ClassVar[str]
    homepage: ClassVar[str]
    capabilities: ClassVar[frozenset[Capability]] = frozenset()
    via: ClassVar[str] = "api"
    ttl: ClassVar[int] = 1800
    setup_hint: ClassVar[str | None] = None
    # pain_points also sends phrase variants ("I wish there was" …) to sources whose search
    # matches phrases inside posts; others get the plain topic only.
    phrase_queries: ClassVar[bool] = True
    # True when every item read costs money (the X API): callers don't over-fetch from it
    paid_per_item: ClassVar[bool] = False

    def __init__(self, ctx: Context):
        self.ctx = ctx

    @property
    def http(self) -> Http:
        return self.ctx.http

    @property
    def settings(self) -> Settings:
        return self.ctx.settings

    def configured(self) -> bool:
        return True

    def item(self, **kw: Any) -> Item:
        kw.setdefault("source", self.name)
        kw.setdefault("via", self.via)
        return Item(**kw)

    async def trending(self, topic: str | None, window: Window, limit: int) -> list[Item]:
        raise NotImplementedError

    async def search(self, query: str, limit: int) -> list[Item]:
        raise NotImplementedError

    async def pain(self, topic: str, limit: int) -> list[Item]:
        return await self.search(topic, limit)

    async def competitors(self, idea: str, limit: int) -> list[Item]:
        return await self.search(idea, limit)

    async def communities(self, idea: str, limit: int) -> list[Item]:
        return []

    async def health(self) -> int:
        if Capability.TRENDING in self.capabilities:
            return len(await self.trending(None, "week", 3))
        return len(await self.search("ai", 3))


def all_sources(ctx: Context, names: Sequence[str] | None = None) -> list[Source]:
    from .sources import SOURCE_CLASSES

    classes = SOURCE_CLASSES
    if names:
        wanted = {n.strip().lower() for n in names}
        classes = [c for c in classes if c.name in wanted]
    return [cls(ctx) for cls in classes]


def _short(exc: BaseException) -> str:
    return f"{type(exc).__name__}: {exc}"[:160]


async def run(
    ctx: Context, sources: Sequence[Source], op: str, *, limit: int, **kwargs: Any
) -> RunResult:
    """Call `op` on every source that supports it, in parallel, within the time budget."""
    capability = OP_CAPABILITY[op]
    eligible = [s for s in sources if capability in s.capabilities]
    statuses: dict[str, SourceStatus] = {}
    results: dict[str, list[Item]] = {}
    cache_keys: dict[str, str] = {}
    tasks: dict[asyncio.Task, Source] = {}
    started = time.monotonic()

    def cached(src: Source) -> tuple[list[Item], bool] | None:
        hit = ctx.store.get(cache_keys[src.name])
        if hit is None:
            return None
        value, fresh = hit
        try:
            return [Item.model_validate(v) for v in value], fresh
        except (ValidationError, TypeError):  # written by an older version: treat as a miss
            return None

    def fail(src: Source, status: str, message: str | None) -> None:
        ms = int((time.monotonic() - started) * 1000)
        stale = cached(src)
        if stale is not None and status not in ("needs_setup",):
            results[src.name] = stale[0][:limit]
            statuses[src.name] = SourceStatus(
                source=src.name, status="stale", count=len(results[src.name]), ms=ms,
                message=f"showing cached results; live call failed ({message})",
            )
        else:
            statuses[src.name] = SourceStatus(
                source=src.name, status=status, ms=ms, message=message  # type: ignore[arg-type]
            )

    async def call(src: Source) -> list[Item]:
        method = getattr(src, op)
        return await asyncio.wait_for(method(limit=limit, **kwargs), ctx.settings.source_timeout)

    for src in eligible:
        scope = f"{src.settings.region}:{src.settings.mastodon_instance}"
        cache_keys[src.name] = (
            f"{src.name}:{op}:{json.dumps(kwargs, sort_keys=True)}:{limit}:{scope}"
        )
        if not src.configured():
            statuses[src.name] = SourceStatus(
                source=src.name, status="needs_setup", message=src.setup_hint
            )
            continue
        hit = cached(src)
        if hit is not None and hit[1]:
            results[src.name] = hit[0][:limit]
            statuses[src.name] = SourceStatus(
                source=src.name, status="ok" if hit[0] else "empty", count=len(results[src.name])
            )
            continue
        tasks[asyncio.create_task(call(src))] = src

    if tasks:
        done, pending = await asyncio.wait(tasks, timeout=ctx.settings.budget)
        for task in pending:
            task.cancel()
        for task in pending:
            fail(tasks[task], "timeout", f"no answer within {ctx.settings.budget:g}s budget")
        for task in done:
            src = tasks[task]
            exc = task.exception()
            if exc is None:
                items = list(task.result())[:limit]
                results[src.name] = items
                ctx.store.set(
                    cache_keys[src.name], [i.model_dump(mode="json") for i in items], src.ttl
                )
                statuses[src.name] = SourceStatus(
                    source=src.name, status="ok" if items else "empty", count=len(items),
                    ms=int((time.monotonic() - started) * 1000),
                )
            elif isinstance(exc, NeedsSetup):
                fail(src, "needs_setup", str(exc) or src.setup_hint)
            elif isinstance(exc, asyncio.TimeoutError | TimeoutError):
                fail(src, "timeout", f"no answer within {ctx.settings.source_timeout:g}s")
            elif isinstance(exc, Blocked):
                fail(src, "blocked", str(exc))
            elif isinstance(exc, RateLimited):
                fail(src, "rate_limited", str(exc))
            else:
                fail(src, "error", _short(exc))

    order = [s.name for s in eligible]
    return RunResult(
        items=_interleave([results.get(n, []) for n in order]),
        statuses=[statuses[n] for n in order if n in statuses],
    )


def _interleave(lists: list[list[Item]]) -> list[Item]:
    out: list[Item] = []
    for i in range(max((len(x) for x in lists), default=0)):
        for x in lists:
            if i < len(x):
                out.append(x[i])
    return out


def user_agent() -> str:
    from . import __version__

    return f"DemandScout/{__version__} (+https://github.com/Anthonysu798/demandscout)"


def make_context(settings: Settings | None = None) -> Context:
    settings = settings or Settings.load()
    return Context(
        settings=settings,
        http=Http(user_agent()),
        store=Store(settings.cache_dir / "demandscout.db"),
    )
