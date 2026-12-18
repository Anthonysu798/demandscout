from pathlib import Path

import respx

from demandscout.sources.betalist import BetaList

FIX = Path(__file__).parent.parent / "fixtures" / "betalist"
FEED = "https://feeds.feedburner.com/BetaList"


def mock():
    respx.get("https://feeds.feedburner.com/robots.txt").respond(status_code=404)
    respx.get(FEED).respond(content=(FIX / "feed.xml").read_bytes())


@respx.mock
async def test_betalist_trending(ctx):
    mock()
    items = await BetaList(ctx).trending(None, "week", 3)
    assert len(items) == 3
    assert all(i.url.startswith("https://betalist.com/startups/") and "?" not in i.url for i in items)
    assert all(i.title and i.source == "betalist" and i.via == "feed" for i in items)
    assert items[0].snippet and " – " not in items[0].title


@respx.mock
async def test_betalist_search_filters(ctx):
    mock()
    assert await BetaList(ctx).search("zzzz-no-such-startup", 5) == []


@respx.mock
async def test_betalist_bad_payload(ctx):
    respx.get("https://feeds.feedburner.com/robots.txt").respond(status_code=404)
    respx.get(FEED).respond(text="<html></html>")
    assert await BetaList(ctx).trending(None, "week", 3) == []
