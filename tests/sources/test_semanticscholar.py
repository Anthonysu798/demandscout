import pytest
import respx

from demandscout.http import RateLimited
from demandscout.sources.semanticscholar import SemanticScholar
from tests.conftest import with_settings

API = "https://api.semanticscholar.org/graph/v1/paper/search"
PAYLOAD = {
    "total": 2,
    "offset": 0,
    "data": [
        {
            "paperId": "abc123",
            "url": "https://www.semanticscholar.org/paper/abc123",
            "title": "Habit tracking apps and behaviour change",
            "year": 2024,
            "citationCount": 12,
            "abstract": "We study habit tracker apps.",
            "publicationDate": "2024-03-01",
        },
        {"paperId": "nourl", "title": "", "url": None},
    ],
}


@respx.mock
async def test_semanticscholar_search(ctx):
    route = respx.get(API).respond(json=PAYLOAD)
    items = await SemanticScholar(with_settings(ctx, semantic_scholar_api_key="k")).search(
        "habit tracker", 5
    )
    assert route.calls[0].request.headers["x-api-key"] == "k"
    assert len(items) == 1
    assert items[0].source == "semanticscholar" and items[0].extra["citations"] == 12
    assert items[0].published is not None


@respx.mock
async def test_semanticscholar_keyless_no_header(ctx):
    route = respx.get(API).respond(json=PAYLOAD)
    await SemanticScholar(ctx).search("x", 3)
    assert "x-api-key" not in route.calls[0].request.headers


@respx.mock
async def test_semanticscholar_rate_limited(ctx):
    respx.get(API).respond(status_code=429, headers={"Retry-After": "60"})
    with pytest.raises(RateLimited):
        await SemanticScholar(ctx).search("x", 3)


@respx.mock
async def test_semanticscholar_bad_payload(ctx):
    respx.get(API).respond(json={})
    assert await SemanticScholar(ctx).search("x", 3) == []
