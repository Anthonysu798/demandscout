import pytest
from mcp import Client
from starlette.testclient import TestClient

from demandscout import sources as sources_pkg
from demandscout.server import build_server, http_app, skill_prompts
from tests.conftest import with_settings
from tests.unit.fakes import FakeDown, FakeForum, FakeKeyed

TOOLS = {"trending", "search", "pain_points", "validate_idea", "competitors", "find_users",
         "read", "sources"}


@pytest.fixture(autouse=True)
def fake_registry(monkeypatch):
    monkeypatch.setattr(sources_pkg, "SOURCE_CLASSES", [FakeForum, FakeDown, FakeKeyed])


async def test_exactly_eight_tools(ctx):
    async with Client(build_server(ctx)) as c:
        tools = (await c.list_tools()).tools
    assert {t.name for t in tools} == TOOLS
    for t in tools:
        assert t.annotations.read_only_hint is True
        assert "format" in t.input_schema["properties"]


async def test_prompts_match_skills(ctx):
    names = {p["name"] for p in skill_prompts()}
    async with Client(build_server(ctx)) as c:
        prompts = (await c.list_prompts()).prompts
    assert {p.name for p in prompts} == names
    assert "validate-idea" in names


async def test_get_prompt_includes_details(ctx):
    async with Client(build_server(ctx)) as c:
        res = await c.get_prompt("validate-idea", {"details": "rent receipts"})
    text = res.messages[0].content.text
    assert "rent receipts" in text


async def test_call_search_returns_text(ctx):
    async with Client(build_server(ctx)) as c:
        res = await c.call_tool("search", {"query": "habit tracker"})
    assert not res.is_error
    text = res.content[0].text
    assert "habit tracker discussion 0" in text
    assert "Sources:" in text


async def test_call_json_format(ctx):
    async with Client(build_server(ctx)) as c:
        res = await c.call_tool("competitors", {"idea": "habit", "format": "json"})
    assert '"items"' in res.content[0].text


async def test_empty_input_is_tool_error(ctx):
    async with Client(build_server(ctx)) as c:
        res = await c.call_tool("search", {"query": " "})
    assert res.is_error
    assert "must not be empty" in res.content[0].text


async def test_http_requires_token(ctx):
    app = http_app(with_settings(ctx, http_token="s3cret"))
    with TestClient(app) as client:
        assert client.post("/mcp", json={}).status_code == 401
        assert client.post("/mcp", json={}, headers={"Authorization": "Bearer wrong"}).status_code == 401
        ok = client.post("/mcp", json={}, headers={"Authorization": "Bearer s3cret"})
        assert ok.status_code != 401


def test_http_refuses_without_token(ctx):
    with pytest.raises(SystemExit):
        http_app(ctx)


async def test_max_items_schema_bounded(ctx):
    async with Client(build_server(ctx)) as c:
        tools = (await c.list_tools()).tools
    for t in tools:
        prop = t.input_schema["properties"].get("max_items")
        assert prop is not None, t.name
        assert prop.get("minimum") == 1 and prop.get("maximum") == 100, t.name


async def test_trending_has_region(ctx):
    async with Client(build_server(ctx)) as c:
        tools = {t.name: t for t in (await c.list_tools()).tools}
    assert "region" in tools["trending"].input_schema["properties"]


async def test_read_tool_unsupported_link(ctx):
    async with Client(build_server(ctx)) as c:
        res = await c.call_tool("read", {"url": "https://example.com/a"})
    assert not res.is_error and "X posts, Reddit posts and Hacker News items" in res.content[0].text
