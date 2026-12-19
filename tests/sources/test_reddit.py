import json
from pathlib import Path

import pytest
import respx

from demandscout.sources import reddit as reddit_mod
from demandscout.sources.reddit import Reddit
from tests.conftest import with_settings

FIX = Path(__file__).parent.parent / "fixtures" / "reddit"
TOKEN = "https://www.reddit.com/api/v1/access_token"
SEARCH = "https://oauth.reddit.com/search"
SUBS = "https://oauth.reddit.com/subreddits/search"


def load(name):
    return json.loads((FIX / name).read_text())


@pytest.fixture(autouse=True)
def _fresh_tokens():
    reddit_mod._TOKENS.clear()
    yield
    reddit_mod._TOKENS.clear()


def keyed(ctx):
    return with_settings(ctx, reddit_client_id="cid", reddit_client_secret="csecret")


def test_reddit_needs_keys(ctx):
    assert not Reddit(ctx).configured()
    assert not Reddit(with_settings(ctx, reddit_client_id="cid")).configured()
    assert Reddit(keyed(ctx)).configured()
    hint = Reddit.setup_hint.lower()
    assert "approved" in hint and "2026-10-31" in hint


@respx.mock
async def test_reddit_search_oauth_and_parse(ctx):
    tok = respx.post(TOKEN).respond(json=load("token.json"))
    route = respx.get(SEARCH).respond(json=load("search.json"))
    c = keyed(ctx)
    items = await Reddit(c).search("habit tracker", 5)

    treq = tok.calls[0].request
    assert treq.headers["Authorization"].startswith("Basic ")
    assert b"grant_type=client_credentials" in treq.content
    req = route.calls[0].request
    assert req.headers["Authorization"] == "bearer test-token-not-real"
    assert req.url.params["q"] == "habit tracker"
    assert req.url.params["sort"] == "relevance" and req.url.params["t"] == "year"
    assert req.url.params["limit"] == "5"

    assert len(items) == 2  # untitled child dropped
    first = items[0]
    assert first.source == "reddit" and first.via == "api"
    assert first.url == (
        "https://www.reddit.com/r/productivity/comments/1j1x4ol/"
        "what_free_habit_tracking_app_do_you_use_no/"
    )
    assert first.engagement == {"points": 412, "comments": 233}
    assert first.extra["subreddit"] == "r/productivity"
    assert first.snippet and first.published is not None
    assert items[1].extra["link"] == "https://habi.app"

    # token is cached: a second call does not ask for a new one
    await Reddit(c).pain("habit tracker", 5)
    assert tok.call_count == 1


@respx.mock
async def test_reddit_communities(ctx):
    respx.post(TOKEN).respond(json=load("token.json"))
    route = respx.get(SUBS).respond(json=load("subreddits.json"))
    items = await Reddit(keyed(ctx)).communities("habit tracker", 5)
    assert route.calls[0].request.url.params["q"] == "habit tracker"
    assert [i.title for i in items] == ["r/productivity", "r/habits"]  # over18 dropped
    assert items[0].url == "https://www.reddit.com/r/productivity/"
    assert items[0].engagement == {"votes": 3200000}


@respx.mock
async def test_reddit_bad_payload(ctx):
    respx.post(TOKEN).respond(json=load("token.json"))
    respx.get(SEARCH).respond(json={})
    assert await Reddit(keyed(ctx)).search("x", 5) == []


@respx.mock
async def test_reddit_bad_token_payload(ctx):
    respx.post(TOKEN).respond(json={"error": "invalid_grant"})
    with pytest.raises(ValueError):
        await Reddit(keyed(ctx)).search("x", 5)


@respx.mock
async def test_reddit_thread_official(ctx):
    import json
    from pathlib import Path

    from tests.conftest import with_settings

    c = with_settings(ctx, reddit_client_id="id", reddit_client_secret="s")
    respx.post("https://www.reddit.com/api/v1/access_token").respond(
        json={"access_token": "t", "expires_in": 3600})
    data = json.loads((Path(__file__).parent.parent / "fixtures/reddit/comments.json").read_text())
    route = respx.get("https://oauth.reddit.com/comments/154a9rm").respond(json=data)
    post, comments = await Reddit(c).thread("154a9rm", 3)
    assert route.calls[0].request.url.params["limit"] == "9"
    assert post.title == "Rental Receipts" and post.engagement["comments"] == 8
    assert [x.author for x in comments][:1] == ["u/eggplantsrin"] and len(comments) == 3


def test_reddit_hint_states_closure():
    assert "March 2027" in Reddit.setup_hint and "reddit_archive" in Reddit.setup_hint
