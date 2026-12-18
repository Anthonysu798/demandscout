import json
from pathlib import Path

import respx

from demandscout.sources.stackexchange import StackExchange

FIX = Path(__file__).parent.parent / "fixtures" / "stackexchange"
URL = "https://api.stackexchange.com/2.3/search/advanced"


def load(name):
    return json.loads((FIX / name).read_text())


@respx.mock
async def test_stackexchange_search(ctx):
    route = respx.get(URL).respond(json=load("search.json"))
    items = await StackExchange(ctx).search("invoice pdf", 3)
    p = route.calls[0].request.url.params
    assert p["q"] == "invoice pdf" and p["site"] == "stackoverflow"
    assert p["sort"] == "votes" and p["filter"] == "withbody" and p["pagesize"] == "3"
    assert len(items) == 3
    first = items[0]
    assert first.source == "stackexchange"
    assert first.url.startswith("https://stackoverflow.com/questions/")
    assert first.snippet and "<" not in first.snippet
    assert first.engagement["votes"] > 0 and "comments" in first.engagement
    assert "&#39;" not in first.title and "&quot;" not in first.title


@respx.mock
async def test_stackexchange_unescapes_titles(ctx):
    data = load("search.json")
    data["items"][0]["title"] = "Can&#39;t render &quot;PDF&quot;"
    respx.get(URL).respond(json=data)
    items = await StackExchange(ctx).pain("pdf", 3)
    assert items[0].title == 'Can\'t render "PDF"'


@respx.mock
async def test_stackexchange_bad_payload(ctx):
    respx.get(URL).respond(json={})
    assert await StackExchange(ctx).search("x", 3) == []


@respx.mock
async def test_stackexchange_throttle_is_rate_limited(ctx):
    import pytest

    from demandscout.http import RateLimited

    respx.get(URL).respond(400, json={
        "error_id": 502, "error_name": "throttle_violation",
        "error_message": "too many requests from this IP, more requests available in 79678 seconds"})
    with pytest.raises(RateLimited, match="STACKEXCHANGE_KEY"):
        await StackExchange(ctx).search("side project", 3)


@respx.mock
async def test_stackexchange_key_sent_when_set(ctx):
    from tests.conftest import with_settings

    route = respx.get(URL).respond(json={"items": []})
    await StackExchange(with_settings(ctx, stackexchange_key="abc")).search("x", 3)
    assert route.calls[0].request.url.params["key"] == "abc"
