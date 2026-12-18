import time

import httpx
import pytest
import respx

from demandscout.http import Blocked, Http, RateLimited

UA = "DemandScout/0.2.0 (+https://github.com/Anthonysu798/demandscout)"


@pytest.fixture
async def http():
    h = Http(UA, min_interval=0, retry_base=0)
    yield h
    await h.aclose()


@respx.mock
async def test_sends_user_agent(http):
    route = respx.get("https://a.test/x").respond(200, json={})
    await http.get("https://a.test/x")
    assert route.calls[0].request.headers["user-agent"] == UA


@respx.mock
async def test_retries_429_then_ok(http):
    route = respx.get("https://a.test/x").mock(
        side_effect=[httpx.Response(429, headers={"Retry-After": "0"}), httpx.Response(200)]
    )
    r = await http.get("https://a.test/x")
    assert r.status_code == 200
    assert route.call_count == 2


@respx.mock
async def test_long_retry_after_raises_rate_limited(http):
    respx.get("https://a.test/x").respond(429, headers={"Retry-After": "120"})
    with pytest.raises(RateLimited):
        await http.get("https://a.test/x")


@respx.mock
async def test_429_exhausted_raises_rate_limited(http):
    route = respx.get("https://a.test/x").respond(429)
    with pytest.raises(RateLimited):
        await http.get("https://a.test/x")
    assert route.call_count == 3


@respx.mock
async def test_no_retry_on_404(http):
    route = respx.get("https://a.test/x").respond(404)
    with pytest.raises(httpx.HTTPStatusError):
        await http.get("https://a.test/x")
    assert route.call_count == 1


@respx.mock
async def test_robots_disallow_raises_blocked(http):
    respx.get("https://b.test/robots.txt").respond(200, text="User-agent: *\nDisallow: /private")
    page = respx.get("https://b.test/private/p").respond(200)
    with pytest.raises(Blocked):
        await http.get("https://b.test/private/p", check_robots=True)
    assert page.call_count == 0


@respx.mock
async def test_robots_ua_specific_block(http):
    respx.get("https://c.test/robots.txt").respond(
        200, text="User-agent: DemandScout\nDisallow: /\n\nUser-agent: *\nAllow: /"
    )
    with pytest.raises(Blocked):
        await http.get("https://c.test/anything", check_robots=True)


@respx.mock
async def test_robots_wildcard_allows(http):
    respx.get("https://d.test/robots.txt").respond(200, text="User-agent: *\nDisallow: /admin")
    respx.get("https://d.test/ok").respond(200)
    assert (await http.get("https://d.test/ok", check_robots=True)).status_code == 200


@respx.mock
async def test_robots_missing_allows(http):
    # RFC 9309: a 4xx robots.txt means no rules.
    respx.get("https://e.test/robots.txt").respond(404)
    respx.get("https://e.test/ok").respond(200)
    assert (await http.get("https://e.test/ok", check_robots=True)).status_code == 200


@respx.mock
async def test_robots_server_error_blocks(http):
    # RFC 9309: a 5xx robots.txt means assume everything is disallowed.
    respx.get("https://g.test/robots.txt").respond(503)
    page = respx.get("https://g.test/ok").respond(200)
    with pytest.raises(Blocked):
        await http.get("https://g.test/ok", check_robots=True)
    assert page.call_count == 0


@respx.mock
async def test_robots_unreachable_blocks_then_retries(http, monkeypatch):
    robots = respx.get("https://h.test/robots.txt").mock(
        side_effect=[httpx.ConnectError("down"), httpx.Response(200, text="")])
    respx.get("https://h.test/ok").respond(200)
    with pytest.raises(Blocked):
        await http.get("https://h.test/ok", check_robots=True)
    clock = time.monotonic() + 3600
    monkeypatch.setattr("demandscout.http.time.monotonic", lambda: clock)
    assert (await http.get("https://h.test/ok", check_robots=True)).status_code == 200
    assert robots.call_count == 2


@respx.mock
async def test_per_host_pacing():
    h = Http(UA, min_interval=0.2, retry_base=0)
    respx.get("https://f.test/x").respond(200)
    t0 = time.monotonic()
    await h.get("https://f.test/x")
    await h.get("https://f.test/x")
    assert time.monotonic() - t0 >= 0.2
    await h.aclose()


@respx.mock
async def test_local_hosts_not_paced():
    # Pacing is politeness to other people's servers; the user's own SearXNG is exempt.
    h = Http(UA, min_interval=0.5, retry_base=0)
    respx.get("http://localhost:8888/search").respond(200)
    t0 = time.monotonic()
    for _ in range(3):
        await h.get("http://localhost:8888/search")
    assert time.monotonic() - t0 < 0.5
    await h.aclose()


@respx.mock
async def test_403_rate_limit_header_is_rate_limited():
    h = Http(UA, min_interval=0, retry_base=0)
    respx.get("https://api.github.test/search").respond(403, headers={"x-ratelimit-remaining": "0"})
    with pytest.raises(RateLimited):
        await h.get("https://api.github.test/search")
    await h.aclose()
