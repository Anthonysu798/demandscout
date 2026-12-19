import json
from pathlib import Path

import httpx
import pytest
import respx

from demandscout.http import RateLimited
from demandscout.sources.xmd import XMd
from tests.conftest import with_settings

FIX = Path(__file__).parent.parent / "fixtures" / "xmd"
BASE = "https://mdfromx.com"


def load(name):
    return json.loads((FIX / name).read_text())


@respx.mock
async def test_xmd_search(ctx):
    route = respx.get(f"{BASE}/api/v1/search").respond(json=load("search.json"))
    items = await XMd(ctx).search("habit tracker", 3)
    p = route.calls[0].request.url.params
    assert p["q"] == "habit tracker" and p["feed"] == "top" and p["format"] == "json"
    assert p["full"] == "true" and p["limit"] == "3"
    assert "authorization" not in route.calls[0].request.headers
    assert len(items) == 3
    first = items[0]
    assert first.source == "x_md" and first.via == "api"
    assert first.url == "https://x.com/trq212/status/2052809885763747935"
    # an X Article: its title is the item title, its preview the snippet
    assert first.title == "Using Claude Code: The Unreasonable Effectiveness of HTML"
    assert first.snippet and first.snippet.startswith("This is now also on the Claude Blog")
    assert first.author == "@trq212" and first.published is not None
    assert first.engagement["likes"] == 18070 and first.engagement["comments"] == 1088
    reply = items[1]
    assert reply.title.startswith("@trq212") and reply.snippet == reply.title


@respx.mock
async def test_xmd_uses_own_url_and_key(ctx):
    c = with_settings(ctx, x_md_url="http://xmd.localhost/", x_md_api_key="k1")
    route = respx.get("http://xmd.localhost/api/v1/search").respond(json={"posts": []})
    assert await XMd(c).search("x", 3) == []
    assert route.calls[0].request.headers["authorization"] == "Bearer k1"


@respx.mock
async def test_xmd_search_unavailable_is_rate_limited(ctx):
    respx.get(f"{BASE}/api/v1/search").respond(
        503, headers={"Retry-After": "30"},
        json={"code": "search_unavailable", "detail": "X search is temporarily unavailable upstream."})
    with pytest.raises(RateLimited, match="x_web"):
        await XMd(ctx).search("habit", 3)


@respx.mock
async def test_xmd_quota_is_rate_limited(ctx):
    respx.get(f"{BASE}/api/v1/search").respond(429, headers={"Retry-After": "40"}, json={})
    with pytest.raises(RateLimited):
        await XMd(ctx).pain("habit", 3)


@respx.mock
async def test_xmd_bad_payload(ctx):
    respx.get(f"{BASE}/api/v1/search").respond(json={"posts": [{"id": 1}, "x", None]})
    assert await XMd(ctx).search("x", 3) == []


async def test_xmd_spares_its_search_quota(ctx):
    assert XMd(ctx).phrase_queries is False


@respx.mock
async def test_xmd_read_post_and_replies(ctx):
    respx.get(f"{BASE}/api/v1/posts").respond(json=load("post.json"))
    replies = respx.get(f"{BASE}/api/v1/posts/2052809885763747935/replies").respond(
        json=load("replies.json"))
    post, comments = await XMd(ctx).read("trq212", "2052809885763747935", 4)
    assert post.title.startswith("Using Claude Code")
    assert post.extra["full_text"].startswith("This is now also on the Claude Blog")
    assert "Markdown has become the dominant file format" in post.extra["full_text"]
    assert replies.calls[0].request.url.params["limit"] == "4"
    assert len(comments) == 4 and comments[0].author == "@AXIS95277"


@respx.mock
async def test_xmd_read_missing_post(ctx):
    respx.get(f"{BASE}/api/v1/posts").respond(404, json={"code": "not_found", "detail": "gone"})
    with pytest.raises(httpx.HTTPStatusError):
        await XMd(ctx).read("a", "1", 3)


@respx.mock
async def test_xmd_read_media_only_post(ctx):
    data = load("post.json")
    data["posts"][0]["article"] = None
    data["posts"][0]["text"] = ""
    respx.get(f"{BASE}/api/v1/posts").respond(json=data)
    respx.get(url__regex=r".*/replies").respond(json={"posts": []})
    post, comments = await XMd(ctx).read("trq212", "2052809885763747935", 3)
    assert post.title == "(post with media only)" and comments == []


@respx.mock
async def test_xmd_read_replies_failure_is_none(ctx):
    respx.get(f"{BASE}/api/v1/posts").respond(json=load("post.json"))
    respx.get(url__regex=r".*/replies").respond(503, json={"detail": "down"})
    post, comments = await XMd(ctx).read("trq212", "2052809885763747935", 3)
    assert comments is None


@respx.mock
async def test_xmd_read_picks_the_requested_post(ctx):
    data = load("post.json")
    other = dict(data["posts"][0], id="999", article=None, text="quoted post")
    data["posts"] = [other, data["posts"][0]]
    respx.get(f"{BASE}/api/v1/posts").respond(json=data)
    respx.get(url__regex=r".*/replies").respond(json={"posts": []})
    post, _ = await XMd(ctx).read("trq212", "2052809885763747935", 3)
    assert post.title.startswith("Using Claude Code")


@respx.mock
async def test_xmd_short_posts_have_no_separate_full_text(ctx):
    respx.get(f"{BASE}/api/v1/posts").respond(json=load("post.json"))
    respx.get(url__regex=r".*/replies").respond(json=load("replies.json"))
    _, comments = await XMd(ctx).read("trq212", "2052809885763747935", 3)
    assert all("full_text" not in c.extra for c in comments)
    long = dict(load("replies.json")["posts"][0], text="word " * 200)
    assert XMd(ctx)._post(long).extra["full_text"].startswith("word word")
