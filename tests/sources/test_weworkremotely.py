from pathlib import Path

import respx

from demandscout.sources.weworkremotely import WeWorkRemotely

FIX = Path(__file__).parent.parent / "fixtures" / "weworkremotely"
FEED = "https://weworkremotely.com/remote-jobs.rss"


def mock():
    respx.get("https://weworkremotely.com/robots.txt").respond(text="User-agent: *\nAllow: /\n")
    respx.get(FEED).respond(content=(FIX / "jobs.rss").read_bytes())


@respx.mock
async def test_weworkremotely_trending(ctx):
    mock()
    items = await WeWorkRemotely(ctx).trending(None, "week", 3)
    assert len(items) == 3
    assert all(i.title and i.url.startswith("https://weworkremotely.com/") for i in items)
    assert all(i.source == "weworkremotely" and i.via == "feed" for i in items)
    assert "utm_" not in items[0].url
    assert items[0].published is not None


@respx.mock
async def test_weworkremotely_search_filters(ctx):
    mock()
    items = await WeWorkRemotely(ctx).search("zzzz-no-such-job", 5)
    assert items == []


@respx.mock
async def test_weworkremotely_bad_payload(ctx):
    respx.get("https://weworkremotely.com/robots.txt").respond(status_code=404)
    respx.get(FEED).respond(text="<html>oops</html>")
    assert await WeWorkRemotely(ctx).trending(None, "week", 3) == []
