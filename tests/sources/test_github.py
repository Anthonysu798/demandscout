import json
from pathlib import Path

import respx

from demandscout.sources.github import GitHub
from tests.conftest import with_settings

FIX = Path(__file__).parent.parent / "fixtures" / "github"
TRENDING = "https://github.com/trending"
API = "https://api.github.com"


def load(name):
    return json.loads((FIX / name).read_text())


def page():
    return (FIX / "trending.html").read_text()


@respx.mock
async def test_github_trending_page(ctx):
    respx.get("https://github.com/robots.txt").respond(200, text="User-agent: *\nAllow: /\n")
    route = respx.get(TRENDING).respond(text=page())
    items = await GitHub(ctx).trending(None, "week", 5)
    assert route.calls[0].request.url.params["since"] == "weekly"
    assert len(items) == 5
    first = items[0]
    assert first.source == "github" and first.via == "page"
    assert first.title == "BitterSecurity/Decepticon"
    assert first.url == "https://github.com/BitterSecurity/Decepticon"
    assert first.engagement["stars"] == 19362
    assert first.extra["stars_period"] == 8324
    assert first.snippet == "Autonomous Hacking Agent for Red Team"
    assert first.extra["language"] == "Python"


@respx.mock
async def test_github_trending_respects_robots(ctx):
    respx.get("https://github.com/robots.txt").respond(200, text="User-agent: *\nDisallow: /trending\n")
    route = respx.get(TRENDING).respond(text=page())
    try:
        await GitHub(ctx).trending(None, "day", 5)
    except Exception as exc:  # Blocked
        assert type(exc).__name__ == "Blocked"
    else:
        raise AssertionError("expected Blocked")
    assert not route.called


@respx.mock
async def test_github_trending_language_topic(ctx):
    respx.get("https://github.com/robots.txt").respond(404)
    route = respx.get(f"{TRENDING}/python").respond(text=page())
    items = await GitHub(ctx).trending("Python", "day", 3)
    assert route.calls[0].request.url.params["since"] == "daily"
    assert len(items) == 3


@respx.mock
async def test_github_trending_topic_filters_rows(ctx):
    respx.get("https://github.com/robots.txt").respond(404)
    respx.get(TRENDING).respond(text=page())
    items = await GitHub(ctx).trending("hacking agent", "month", 5)
    assert items and items[0].title == "BitterSecurity/Decepticon"
    assert await GitHub(ctx).trending("zzqqxx", "month", 5) == []


@respx.mock
async def test_github_search_with_token(ctx):
    route = respx.get(f"{API}/search/repositories").respond(json=load("repos.json"))
    items = await GitHub(with_settings(ctx, github_token="ghp_test")).search("habit tracker", 3)
    req = route.calls[0].request
    assert req.headers["Authorization"] == "Bearer ghp_test"
    assert req.url.params["q"] == "habit tracker" and req.url.params["sort"] == "stars"
    assert len(items) == 3
    assert items[0].title == "HabitRPG/habitica" and items[0].via == "api"
    assert items[0].url == "https://github.com/HabitRPG/habitica"
    assert items[0].engagement["stars"] > 1000


@respx.mock
async def test_github_search_without_token(ctx):
    route = respx.get(f"{API}/search/repositories").respond(json=load("repos.json"))
    await GitHub(ctx).competitors("habit tracker", 3)
    assert "Authorization" not in route.calls[0].request.headers


@respx.mock
async def test_github_pain_feature_requests(ctx):
    route = respx.get(f"{API}/search/issues").respond(json=load("issues.json"))
    items = await GitHub(ctx).pain("invoicing", 3)
    params = route.calls[0].request.url.params
    assert params["q"] == 'invoicing "feature request" is:issue'
    assert params["sort"] == "reactions"
    assert len(items) == 3
    first = items[0]
    assert first.url.startswith("https://github.com/") and "/issues/" in first.url
    assert first.engagement["votes"] > 0 and "comments" in first.engagement


@respx.mock
async def test_github_bad_payload(ctx):
    respx.get(f"{API}/search/repositories").respond(json={})
    assert await GitHub(ctx).search("x", 3) == []
    respx.get("https://github.com/robots.txt").respond(404)
    respx.get(TRENDING).respond(text="<html><body>nothing</body></html>")
    assert await GitHub(ctx).trending(None, "week", 3) == []


def test_github_phrase_queries_only_with_token(ctx):
    from demandscout.sources.github import GitHub
    from tests.conftest import with_settings

    assert GitHub(ctx).phrase_queries is False
    assert GitHub(with_settings(ctx, github_token="t")).phrase_queries is True
