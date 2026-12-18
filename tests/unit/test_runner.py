import asyncio
import time

from demandscout.models import Capability, Item
from demandscout.registry import NeedsSetup, Source, run
from tests.conftest import with_settings
from tests.unit.fakes import FakeForum


def item(src, n):
    return Item(title=f"{src}-{n}", url=f"https://{src}.test/{n}", source=src, via="api")


def fake(name, *, delay=0.0, n=2, exc=None, caps=(Capability.SEARCH,), configured=True):
    calls = {"count": 0}

    class Fake(Source):
        title = name
        homepage = f"https://{name}.test"
        capabilities = frozenset(caps)
        setup_hint = f"Set {name.upper()}_KEY"

        def configured(self):
            return configured

        async def search(self, query, limit):
            calls["count"] += 1
            await asyncio.sleep(delay)
            if exc:
                raise exc
            return [item(name, i) for i in range(n)]

    Fake.name = name
    Fake.calls = calls
    return Fake


async def test_parallel_not_sequential(ctx):
    srcs = [fake(f"s{i}", delay=0.3)(ctx) for i in range(3)]
    t0 = time.monotonic()
    r = await run(ctx, srcs, "search", limit=5, query="q")
    assert time.monotonic() - t0 < 0.6
    assert len(r.items) == 6


async def test_slow_source_times_out_others_return(ctx):
    c = with_settings(ctx, source_timeout=0.2)
    r = await run(c, [fake("slow", delay=1)(c), fake("fast")(c)], "search", limit=5, query="q")
    st = {s.source: s.status for s in r.statuses}
    assert st == {"slow": "timeout", "fast": "ok"}
    assert len(r.items) == 2


async def test_overall_budget(ctx):
    c = with_settings(ctx, source_timeout=5, budget=0.3)
    t0 = time.monotonic()
    r = await run(c, [fake("slow", delay=2)(c)], "search", limit=5, query="q")
    assert time.monotonic() - t0 < 0.6
    assert r.statuses[0].status == "timeout"


async def test_error_isolated(ctx):
    r = await run(
        ctx, [fake("bad", exc=ValueError("boom"))(ctx), fake("good")(ctx)], "search",
        limit=5, query="q",
    )
    st = {s.source: s for s in r.statuses}
    assert st["bad"].status == "error"
    assert "ValueError: boom" in st["bad"].message
    assert st["good"].status == "ok"


async def test_needs_setup_status(ctx):
    r = await run(ctx, [fake("k", configured=False)(ctx)], "search", limit=5, query="q")
    assert r.statuses[0].status == "needs_setup"
    assert r.statuses[0].message == "Set K_KEY"


async def test_needs_setup_raised(ctx):
    r = await run(ctx, [fake("k", exc=NeedsSetup("budget reached"))(ctx)], "search",
                  limit=5, query="q")
    assert (r.statuses[0].status, r.statuses[0].message) == ("needs_setup", "budget reached")


async def test_cache_hit_skips_call(ctx):
    F = fake("c")
    await run(ctx, [F(ctx)], "search", limit=5, query="q")
    r = await run(ctx, [F(ctx)], "search", limit=5, query="q")
    assert F.calls["count"] == 1
    assert len(r.items) == 2
    assert r.statuses[0].status == "ok"


async def test_stale_used_on_failure(ctx):
    good = fake("s")
    good.ttl = 0
    await run(ctx, [good(ctx)], "search", limit=5, query="q")
    bad = fake("s", exc=RuntimeError("down"))
    r = await run(ctx, [bad(ctx)], "search", limit=5, query="q")
    assert r.statuses[0].status == "stale"
    assert len(r.items) == 2


async def test_capability_filter(ctx):
    r = await run(ctx, [fake("t", caps=(Capability.TRENDING,))(ctx)], "search", limit=5, query="q")
    assert r.statuses == [] and r.items == []


async def test_interleave_order(ctx):
    r = await run(ctx, [fake("a", n=3)(ctx), fake("b", n=1)(ctx)], "search", limit=5, query="q")
    assert [i.title for i in r.items] == ["a-0", "b-0", "a-1", "a-2"]


async def test_limit_per_source(ctx):
    r = await run(ctx, [fake("a", n=10)(ctx)], "search", limit=3, query="q")
    assert len(r.items) == 3


async def test_all_sources_down_returns_statuses(ctx):
    srcs = [fake(f"d{i}", exc=ConnectionError("no network"))(ctx) for i in range(3)]
    r = await run(ctx, srcs, "search", limit=5, query="q")
    assert r.items == []
    assert [s.status for s in r.statuses] == ["error"] * 3


async def test_cache_key_includes_region(ctx):


    calls = []

    class Regional(FakeForum):
        name = "regional"

        async def search(self, query, limit):
            calls.append(self.settings.region)
            return [self._it(f"{query} in {self.settings.region}", self.settings.region)]

    await run(with_settings(ctx, region="us"), [Regional(with_settings(ctx, region="us"))],
              "search", limit=3, query="habit")
    r = await run(with_settings(ctx, region="gb"), [Regional(with_settings(ctx, region="gb"))],
                  "search", limit=3, query="habit")
    assert calls == ["us", "gb"]
    assert r.items[0].title == "habit in gb"


async def test_bad_cache_entry_is_a_miss(ctx):
    calls = []

    class Fresh(FakeForum):
        name = "fresh"

        async def search(self, query, limit):
            calls.append(query)
            return [self._it("new", "n")]

    src = Fresh(ctx)
    r1 = await run(ctx, [src], "search", limit=3, query="q")
    key = next(k for k in ctx.store._db.execute("SELECT key FROM cache").fetchall())[0]
    ctx.store.set(key, [{"not": "an item"}], 3600)
    r2 = await run(ctx, [src], "search", limit=3, query="q")
    assert r1.items and r2.items[0].title == "new" and len(calls) == 2
