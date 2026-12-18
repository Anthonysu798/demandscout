import json
from pathlib import Path

import respx

from demandscout.sources.huggingface import HuggingFace

FIX = Path(__file__).parent.parent / "fixtures" / "huggingface"
API = "https://huggingface.co/api"


def load(name):
    return json.loads((FIX / name).read_text())


def mock_trending():
    respx.get(f"{API}/models", params={"sort": "trendingScore"}).respond(json=load("models.json"))
    respx.get(f"{API}/spaces", params={"sort": "trendingScore"}).respond(json=load("spaces.json"))
    respx.get(f"{API}/daily_papers").respond(json=load("papers.json"))


@respx.mock
async def test_huggingface_trending_interleaves(ctx):
    mock_trending()
    items = await HuggingFace(ctx).trending(None, "week", 6)
    assert len(items) == 6
    kinds = [i.extra["kind"] for i in items[:3]]
    assert kinds == ["model", "space", "paper"]
    model, space, paper = items[:3]
    assert model.url == f"https://huggingface.co/{model.title}"
    assert model.engagement["likes"] > 0 and "downloads" in model.engagement
    assert space.url.startswith("https://huggingface.co/spaces/")
    assert paper.url.startswith("https://huggingface.co/papers/")
    assert paper.engagement["votes"] >= 0 and paper.snippet
    assert all(i.source == "huggingface" for i in items)


@respx.mock
async def test_huggingface_trending_topic_filters(ctx):
    mock_trending()
    word = load("models.json")[0]["id"].split("/")[0]
    items = await HuggingFace(ctx).trending(word, "week", 5)
    assert items and all(word.lower() in (i.title + i.url).lower() for i in items)


@respx.mock
async def test_huggingface_search(ctx):
    m = respx.get(f"{API}/models", params={"search": "whisper"}).respond(
        json=load("models_search.json")
    )
    s = respx.get(f"{API}/spaces", params={"search": "whisper"}).respond(
        json=load("spaces_search.json")
    )
    items = await HuggingFace(ctx).search("whisper", 4)
    assert m.called and s.called
    assert len(items) == 4
    assert {i.extra["kind"] for i in items} == {"model", "space"}
    assert all(i.title and i.url.startswith("https://huggingface.co/") for i in items)


@respx.mock
async def test_huggingface_bad_payload(ctx):
    respx.get(f"{API}/models").respond(json={})
    respx.get(f"{API}/spaces").respond(json={"error": "x"})
    respx.get(f"{API}/daily_papers").respond(json=[{"nope": 1}])
    assert await HuggingFace(ctx).search("x", 3) == []
    assert await HuggingFace(ctx).trending(None, "week", 3) == []
