import json
from pathlib import Path

import httpx
import pytest
import respx

from demandscout.registry import NeedsSetup, run
from demandscout.sources.x import X
from tests.conftest import with_settings

FIX = Path(__file__).parent.parent / "fixtures" / "x"
RECENT = "https://api.x.com/2/tweets/search/recent"


def load(name):
    return json.loads((FIX / name).read_text())


def keyed(ctx, **kw):
    return with_settings(ctx, x_bearer_token="x-test-token", **kw)


def test_x_needs_token(ctx):
    assert not X(ctx).configured()
    assert X(keyed(ctx)).configured()
    assert "X_BEARER_TOKEN" in X.setup_hint


@respx.mock
async def test_x_search_request_and_parse(ctx):
    route = respx.get(RECENT).respond(json=load("recent_search.json"))
    items = await X(keyed(ctx)).search("habit tracker", 5)
    req = route.calls[0].request
    assert req.headers["Authorization"] == "Bearer x-test-token"
    params = req.url.params
    assert params["query"] == "habit tracker -is:retweet lang:en"
    assert params["max_results"] == "10"  # clamped up to X's minimum
    assert "public_metrics" in params["tweet.fields"]
    assert len(items) == 2
    first = items[0]
    assert first.source == "x" and first.via == "api"
    assert first.url == "https://x.com/i/web/status/1867000000000000001"
    assert first.engagement == {"likes": 87, "comments": 12}
    assert first.published is not None and first.title and first.snippet


@respx.mock
async def test_x_clamps_and_clips(ctx):
    route = respx.get(RECENT).respond(json={"meta": {"result_count": 0}})
    await X(keyed(ctx)).search("a" * 500, 500)
    params = route.calls[0].request.url.params
    assert params["max_results"] == "100"
    assert params["query"] == "a" * 200 + " -is:retweet lang:en"


@respx.mock
async def test_x_records_spend(ctx):
    respx.get(RECENT).respond(json=load("recent_search.json"))
    c = keyed(ctx)
    await X(c).search("habit tracker", 10)
    assert c.store.spent_today("x") == pytest.approx(2 * 0.005)


@respx.mock
async def test_x_budget_blocks_call(ctx):
    route = respx.get(RECENT).respond(json=load("recent_search.json"))
    c = keyed(ctx, x_daily_budget_usd=0.10)
    c.store.add_spend("x", 0.06)  # 0.06 + 10 posts * 0.005 = 0.11 > 0.10
    with pytest.raises(NeedsSetup, match=r"X daily budget of \$0\.10 reached"):
        await X(c).search("habit tracker", 10)
    assert not route.called
    result = await run(c, [X(c)], "search", limit=10, query="habit tracker")
    assert result.statuses[0].status == "needs_setup"
    assert "X_DAILY_BUDGET_USD" in (result.statuses[0].message or "")
    assert not route.called


@respx.mock
async def test_x_budget_allows_exact_cap(ctx):
    route = respx.get(RECENT).respond(json={"meta": {"result_count": 0}})
    c = keyed(ctx, x_daily_budget_usd=0.10)
    c.store.add_spend("x", 0.05)  # 0.05 + 0.05 == cap: allowed
    assert await X(c).search("habit tracker", 10) == []
    assert route.called


@respx.mock
async def test_x_rejected_token_needs_setup(ctx):
    respx.get(RECENT).respond(401, json={"title": "Unauthorized"})
    with pytest.raises(NeedsSetup, match="X_BEARER_TOKEN"):
        await X(keyed(ctx)).search("habit tracker", 10)


@respx.mock
async def test_x_bad_payload(ctx):
    respx.get(RECENT).respond(json={})
    c = keyed(ctx)
    assert await X(c).search("x", 10) == []
    assert c.store.spent_today("x") == 0
    respx.get(RECENT).respond(json={"data": [{"id": "1"}, {"text": "no id"}, "junk"]})
    assert await X(c).search("x", 10) == []


@respx.mock
async def test_x_parallel_calls_respect_cap(ctx):
    import asyncio

    c = with_settings(ctx, x_bearer_token="t", x_daily_budget_usd=1.0)
    c.store.add_spend("x", 0.95)
    async def slow(request):  # a real request yields to other tasks while in flight
        await asyncio.sleep(0.01)
        return httpx.Response(200, json={"data": [
            {"id": str(i), "text": f"post {i}"} for i in range(10)]})

    route = respx.get(RECENT).mock(side_effect=slow)
    got = await asyncio.gather(*(X(c).search("rent ledger", 10) for _ in range(6)),
                               return_exceptions=True)
    assert route.call_count == 1
    assert sum(isinstance(g, list) for g in got) == 1
    assert c.store.spent_today("x") <= 1.0
