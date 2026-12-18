from pathlib import Path

import respx

from demandscout.sources.arxiv import Arxiv

FIX = Path(__file__).parent.parent / "fixtures" / "arxiv"
API = "https://export.arxiv.org/api/query"


@respx.mock
async def test_arxiv_trending_newest(ctx):
    route = respx.get(API).respond(content=(FIX / "query.xml").read_bytes())
    items = await Arxiv(ctx).trending(None, "week", 3)
    params = route.calls[0].request.url.params
    assert params["sortBy"] == "submittedDate" and "cat:cs.AI" in params["search_query"]
    assert len(items) == 3
    assert all(i.title and i.url.startswith("https://arxiv.org/abs/") for i in items)
    assert items[0].source == "arxiv" and items[0].published is not None
    assert items[0].tags


@respx.mock
async def test_arxiv_search_query(ctx):
    route = respx.get(API).respond(content=(FIX / "query.xml").read_bytes())
    assert await Arxiv(ctx).search("habit tracker", 3)
    q = route.calls[0].request.url.params["search_query"]
    assert q == "all:habit AND all:tracker"


@respx.mock
async def test_arxiv_bad_payload(ctx):
    respx.get(API).respond(text="<html>bad</html>")
    assert await Arxiv(ctx).search("x", 3) == []
