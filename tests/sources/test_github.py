import json
from pathlib import Path

import httpx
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
    # in:title,body keeps busy issues that only mention the words in comments out of the top
    assert params["q"] == 'invoicing "feature request" is:issue in:title,body'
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


IDEA = "a tool that turns flaky CI test failures into GitHub issues automatically"


@respx.mock
async def test_github_search_sends_keywords_not_the_sentence(ctx):
    # Repository search matches every word, so a whole sentence finds nothing.
    route = respx.get(f"{API}/search/repositories").respond(json=load("repos.json"))
    await GitHub(ctx).competitors(IDEA, 3)
    assert route.calls[0].request.url.params["q"] == "flaky ci test failures"
    assert route.call_count == 1


@respx.mock
async def test_github_search_retries_with_fewer_keywords(ctx):
    route = respx.get(f"{API}/search/repositories").mock(side_effect=[
        httpx.Response(200, json={"total_count": 0, "items": []}),
        httpx.Response(200, json=load("repos.json")),
    ])
    items = await GitHub(ctx).search(IDEA, 3)
    assert [c.request.url.params["q"] for c in route.calls] == [
        "flaky ci test failures", "flaky ci"]
    assert len(items) == 3


@respx.mock
async def test_github_short_query_no_retry(ctx):
    route = respx.get(f"{API}/search/repositories").respond(json={"items": []})
    assert await GitHub(ctx).search("habit tracker", 3) == []
    assert route.call_count == 1


@respx.mock
async def test_github_pain_long_topic_uses_keywords(ctx):
    route = respx.get(f"{API}/search/issues").respond(json=load("issues.json"))
    await GitHub(ctx).pain(IDEA, 3)
    assert route.calls[0].request.url.params["q"] == (
        'flaky ci test failures "feature request" is:issue in:title,body')


@respx.mock
async def test_github_pain_keeps_quoted_phrase_queries(ctx):
    route = respx.get(f"{API}/search/issues").respond(json=load("issues.json"))
    await GitHub(ctx).pain('"I wish there was" flaky ci test', 3)
    assert route.calls[0].request.url.params["q"] == (
        '"I wish there was" flaky ci test "feature request" is:issue in:title,body')


@respx.mock
async def test_github_search_keeps_qualifier_and_quoted_queries(ctx):
    route = respx.get(f"{API}/search/repositories").respond(json={"items": []})
    await GitHub(ctx).search("language:python stars:>1000 scraper", 3)
    await GitHub(ctx).search('"rent ledger" ontario', 3)
    assert [c.request.url.params["q"] for c in route.calls] == [
        "language:python stars:>1000 scraper", '"rent ledger" ontario']


@respx.mock
async def test_github_three_keywords_retry_with_two(ctx):
    route = respx.get(f"{API}/search/repositories").respond(json={"items": []})
    await GitHub(ctx).search("flaky test quarantine", 3)
    assert [c.request.url.params["q"] for c in route.calls] == [
        "flaky test quarantine", "flaky test"]
