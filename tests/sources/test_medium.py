from pathlib import Path

import pytest
import respx

from demandscout.http import Blocked
from demandscout.sources.medium import Medium

FIX = Path(__file__).parent.parent / "fixtures" / "medium"
ROBOTS = "https://medium.com/robots.txt"


@respx.mock
async def test_medium_trending_default_tag(ctx):
    respx.get(ROBOTS).respond(text="User-Agent: *\nDisallow: /m/\n")
    route = respx.get("https://medium.com/feed/tag/startup").respond(
        content=(FIX / "tag.xml").read_bytes()
    )
    items = await Medium(ctx).trending(None, "week", 3)
    assert route.called
    assert len(items) == 3
    assert all(i.title and i.url.startswith("https://") and "medium.com/" in i.url for i in items)
    assert all(i.source == "medium" and i.via == "feed" for i in items)
    assert "?source=" not in items[0].url
    assert items[0].published is not None and items[0].author


@respx.mock
async def test_medium_search_uses_tag(ctx):
    respx.get(ROBOTS).respond(status_code=404)
    route = respx.get("https://medium.com/feed/tag/invoicing").respond(
        content=(FIX / "tag.xml").read_bytes()
    )
    assert await Medium(ctx).search("Invoicing for freelancers", 5)
    assert route.called


@respx.mock
async def test_medium_respects_robots(ctx):
    respx.get(ROBOTS).respond(text="User-agent: *\nDisallow: /\n")
    with pytest.raises(Blocked):
        await Medium(ctx).trending(None, "week", 3)


@respx.mock
async def test_medium_bad_payload(ctx):
    respx.get(ROBOTS).respond(status_code=404)
    respx.get("https://medium.com/feed/tag/startup").respond(text="<html>nope</html>")
    assert await Medium(ctx).trending(None, "week", 3) == []
