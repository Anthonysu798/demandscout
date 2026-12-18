from pathlib import Path

import pytest
import respx

from demandscout.http import Blocked
from demandscout.sources.replicate import Replicate

FIX = Path(__file__).parent.parent / "fixtures" / "replicate"
PAGE = "https://replicate.com/explore"
ROBOTS = "https://replicate.com/robots.txt"


@respx.mock
async def test_replicate_trending(ctx):
    respx.get(ROBOTS).respond(text="User-agent: *\nAllow: /\n")
    respx.get(PAGE).respond(text=(FIX / "explore.html").read_text())
    items = await Replicate(ctx).trending(None, "week", 10)
    assert 1 <= len(items) <= 5
    assert all(i.title and "/" in i.title and i.url.startswith("https://replicate.com/") for i in items)
    assert all(i.source == "replicate" and i.via == "page" for i in items)
    assert items[0].snippet and items[0].extra["runs"].endswith("runs")
    assert len({i.url for i in items}) == len(items)


@respx.mock
async def test_replicate_robots_blocked(ctx):
    respx.get(ROBOTS).respond(text="User-agent: *\nDisallow: /\n")
    with pytest.raises(Blocked):
        await Replicate(ctx).trending(None, "week", 3)


@respx.mock
async def test_replicate_bad_payload(ctx):
    respx.get(ROBOTS).respond(status_code=404)
    respx.get(PAGE).respond(text="<html><body>nothing</body></html>")
    assert await Replicate(ctx).trending(None, "week", 3) == []
