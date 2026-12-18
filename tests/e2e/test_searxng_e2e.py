import os

import pytest

from demandscout import tools
from demandscout.registry import make_context

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(not os.environ.get("SEARXNG_URL"), reason="SEARXNG_URL not set"),
]


async def test_searxng_search_route(tmp_path, monkeypatch):
    monkeypatch.setenv("DEMANDSCOUT_CACHE_DIR", str(tmp_path))
    ctx = make_context()
    try:
        r = await tools.search(ctx, "habit tracker", sources=["indiehackers", "reddit_web"])
    finally:
        await ctx.http.aclose()
    assert r.items, r.statuses
    assert all(i.via == "search" for i in r.items)
