from pathlib import Path

import respx

from demandscout.sources.producthunt import ProductHunt

FIX = Path(__file__).parent.parent / "fixtures" / "producthunt"
FEED = "https://www.producthunt.com/feed"


def mock_feed(body=None):
    respx.get("https://www.producthunt.com/robots.txt").respond(404)
    return respx.get(FEED).respond(
        text=body if body is not None else (FIX / "feed.xml").read_text(),
        headers={"content-type": "application/atom+xml"},
    )


@respx.mock
async def test_producthunt_trending(ctx):
    mock_feed()
    items = await ProductHunt(ctx).trending(None, "day", 5)
    assert len(items) == 5
    first = items[0]
    assert first.source == "producthunt" and first.via == "feed"
    assert first.url.startswith("https://www.producthunt.com/products/")
    assert first.title and first.snippet
    assert "<" not in first.snippet and "Discussion" not in first.snippet
    assert first.author and first.published is not None


@respx.mock
async def test_producthunt_search_filters(ctx):
    mock_feed()
    items = await ProductHunt(ctx).search("calendar app", 5)
    assert [i.title for i in items] == ["Asa: Calendar"]
    assert await ProductHunt(ctx).competitors("zzqq nothing", 5) == []


@respx.mock
async def test_producthunt_search_ignores_generic_words_and_ranks_by_matches(ctx):
    mock_feed()
    # "turns" and "tool" are not keywords; the calendar entry matches both real keywords
    items = await ProductHunt(ctx).search("a tool that turns calendar invites into iCloud events", 5)
    assert items and items[0].title == "Asa: Calendar"
    assert await ProductHunt(ctx).search("a tool that turns zzqq into things", 5) == []


@respx.mock
async def test_producthunt_respects_robots(ctx):
    respx.get("https://www.producthunt.com/robots.txt").respond(
        200, text="User-agent: *\nDisallow: /feed\n"
    )
    route = respx.get(FEED).respond(text="")
    try:
        await ProductHunt(ctx).trending(None, "day", 5)
    except Exception as exc:
        assert type(exc).__name__ == "Blocked"
    else:
        raise AssertionError("expected Blocked")
    assert not route.called


@respx.mock
async def test_producthunt_bad_payload(ctx):
    mock_feed("<html><body>not a feed</body></html>")
    assert await ProductHunt(ctx).trending(None, "day", 5) == []
