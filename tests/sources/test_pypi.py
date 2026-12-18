from pathlib import Path

import respx

from demandscout.sources.pypi import PyPI

FIX = Path(__file__).parent.parent / "fixtures" / "pypi"
NEW = "https://pypi.org/rss/packages.xml"
UPD = "https://pypi.org/rss/updates.xml"


def mock_all():
    respx.get("https://pypi.org/robots.txt").respond(text="User-agent: *\nDisallow: /search*\n")
    respx.get(NEW).respond(content=(FIX / "packages.xml").read_bytes())
    respx.get(UPD).respond(content=(FIX / "updates.xml").read_bytes())


@respx.mock
async def test_pypi_trending_newest(ctx):
    mock_all()
    items = await PyPI(ctx).trending(None, "week", 3)
    assert len(items) == 3
    assert all(i.title and i.url.startswith("https://pypi.org/project/") for i in items)
    assert all(i.source == "pypi" and i.via == "feed" for i in items)
    assert "added to PyPI" not in items[0].title


@respx.mock
async def test_pypi_search_filters_words(ctx):
    mock_all()
    items = await PyPI(ctx).search("django", 5)
    assert items
    assert all("django" in (i.title + " " + (i.snippet or "")).lower() for i in items)
    assert len({i.title for i in items}) == len(items)


@respx.mock
async def test_pypi_bad_payload(ctx):
    respx.get("https://pypi.org/robots.txt").respond(status_code=404)
    respx.get(NEW).respond(text="<html></html>")
    respx.get(UPD).respond(text="<html></html>")
    assert await PyPI(ctx).search("x", 3) == []
