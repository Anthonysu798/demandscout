import copy
import json
from pathlib import Path

import httpx
import pytest
import respx

from demandscout.sources.bluesky import Bluesky
from tests.conftest import with_settings

FIX = Path(__file__).parent.parent / "fixtures" / "bluesky"
SESSION = "https://bsky.social/xrpc/com.atproto.server.createSession"
SEARCH = "https://bsky.social/xrpc/app.bsky.feed.searchPosts"


def load(name):
    return json.loads((FIX / name).read_text())


@pytest.fixture(autouse=True)
def _fresh_logins():
    from demandscout.sources import bluesky as bsky_mod

    bsky_mod._TOKENS.clear()
    yield
    bsky_mod._TOKENS.clear()


def keyed(ctx):
    return with_settings(ctx, bluesky_handle="me.bsky.social", bluesky_app_password="app-pw")


def test_bluesky_needs_keys(ctx):
    src = Bluesky(ctx)
    assert not src.configured()
    assert "BLUESKY_HANDLE" in src.setup_hint
    assert Bluesky(keyed(ctx)).configured()


@respx.mock
async def test_bluesky_search(ctx):
    session = respx.post(SESSION).respond(json=load("session.json"))
    route = respx.get(SEARCH).respond(json=load("search.json"))
    src = Bluesky(keyed(ctx))
    items = await src.search("habit tracker", 3)
    assert json.loads(session.calls[0].request.content) == {
        "identifier": "me.bsky.social", "password": "app-pw"
    }
    req = route.calls[0].request
    assert req.headers["Authorization"] == "Bearer test-access-jwt"
    assert req.url.params["sort"] == "top" and req.url.params["q"] == "habit tracker"
    assert len(items) == 3
    first = items[0]
    assert first.source == "bluesky" and first.via == "api"
    assert first.url == "https://bsky.app/profile/bsky.app/post/3n4uxvt5rns2s"
    assert first.title and len(first.title) <= 120 and first.snippet
    assert first.engagement["likes"] > 0 and "comments" in first.engagement
    assert first.published is not None
    # the session token is cached on the instance
    await src.pain("invoicing", 3)
    assert session.call_count == 1 and route.call_count == 2


@respx.mock
async def test_bluesky_communities_from_hashtags(ctx):
    data = load("search.json")
    posts = data["posts"]
    p0 = copy.deepcopy(posts[0])
    p0["record"]["facets"] = [{
        "index": {"byteStart": 0, "byteEnd": 14},
        "features": [{"$type": "app.bsky.richtext.facet#tag", "tag": "buildinpublic"}],
    }]
    p1 = copy.deepcopy(posts[1])
    p1["record"]["text"] += " #BuildInPublic #indiedev"
    data["posts"] = [p0, p1, posts[2]]
    respx.post(SESSION).respond(json=load("session.json"))
    respx.get(SEARCH).respond(json=data)
    items = await Bluesky(keyed(ctx)).communities("habit tracker", 5)
    assert items[0].title == "#buildinpublic"
    assert items[0].url == "https://bsky.app/hashtag/buildinpublic"
    assert items[0].engagement["votes"] == 2
    assert {i.title for i in items} == {"#buildinpublic", "#indiedev"}


@respx.mock
async def test_bluesky_bad_payload(ctx):
    respx.post(SESSION).respond(json=load("session.json"))
    respx.get(SEARCH).respond(json={})
    assert await Bluesky(keyed(ctx)).search("x", 3) == []


@respx.mock
async def test_bluesky_bad_session(ctx):
    respx.post(SESSION).respond(json={})
    try:
        await Bluesky(keyed(ctx)).search("x", 3)
    except ValueError:
        return
    raise AssertionError("expected ValueError")


@respx.mock
async def test_bluesky_logs_in_once_across_instances(ctx):
    import asyncio

    from demandscout.sources import bluesky as bsky_mod

    bsky_mod._TOKENS.clear()
    login = respx.post(SESSION).respond(json={"accessJwt": "jwt"})
    respx.get(url__startswith="https://bsky.social/xrpc/app.bsky.feed.searchPosts").respond(
        json={"posts": []})
    c = keyed(ctx)
    await asyncio.gather(*(Bluesky(c).search("rent", 5) for _ in range(5)))
    await Bluesky(c).search("rent", 5)
    assert login.call_count == 1


@respx.mock
async def test_bluesky_expired_token_relogs_once(ctx):
    from demandscout.sources import bluesky as bsky_mod

    bsky_mod._TOKENS.clear()
    bsky_mod._TOKENS["me.bsky.social"] = "old"
    login = respx.post(SESSION).respond(json={"accessJwt": "new"})
    search = respx.get(url__startswith=SEARCH).mock(side_effect=[
        httpx.Response(400, json={"error": "ExpiredToken"}), httpx.Response(200, json={"posts": []})])
    assert await Bluesky(keyed(ctx)).search("rent", 5) == []
    assert login.call_count == 1 and search.call_count == 2
    assert search.calls[1].request.headers["Authorization"] == "Bearer new"
