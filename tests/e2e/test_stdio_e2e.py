"""End-to-end: launch the real server as a subprocess over stdio, like an MCP client does."""

import os
import sys
import time

import pytest
from mcp import Client
from mcp.client.stdio import StdioServerParameters

TOOLS = {"trending", "search", "pain_points", "validate_idea", "competitors", "find_users",
         "read", "sources"}
SKILLS = {"find-an-idea", "validate-idea", "first-100-users", "weekly-brief"}


def params(tmp_path, **env):
    full = {**os.environ, "DEMANDSCOUT_CACHE_DIR": str(tmp_path), **env}
    return StdioServerParameters(command=sys.executable, args=["-m", "demandscout.cli"], env=full)


async def test_stdio_lists_tools_and_prompts(tmp_path):
    async with Client(params(tmp_path)) as c:
        assert {t.name for t in (await c.list_tools()).tools} == TOOLS
        assert {p.name for p in (await c.list_prompts()).prompts} == SKILLS


async def test_stdio_sources_tool_without_network(tmp_path):
    async with Client(params(tmp_path)) as c:
        res = await c.call_tool("sources", {})
    assert not res.is_error
    text = res.content[0].text
    assert "Sources:" in text and "hackernews" in text


CALLS = [
    ("trending", {}, 5),
    ("search", {"query": "habit tracker"}, 5),
    ("competitors", {"idea": "habit tracker"}, 5),
    ("pain_points", {"topic": "invoicing"}, 1),
    ("validate_idea", {"idea": "rent receipts for small landlords"}, 0),
    ("find_users", {"idea": "tip pool calculator for restaurants"}, 0),
    ("read", {"url": "https://news.ycombinator.com/item?id=7501821"}, 2),
    ("read", {"url": "https://www.reddit.com/r/OntarioLandlord/comments/154a9rm/rental_receipts/"}, 0),
    ("read", {"url": "https://x.com/trq212/status/2052809885763747935"}, 0),
    ("sources", {"check": True}, 0),
]


@pytest.mark.live
@pytest.mark.parametrize("tool,args,min_items", CALLS,
                         ids=[c[0] + (f"-{c[1]['url'].split('/')[2]}" if "url" in c[1] else "")
                              for c in CALLS])
async def test_stdio_each_tool_answers(tmp_path, tool, args, min_items):
    async with Client(params(tmp_path)) as c:
        t0 = time.monotonic()
        res = await c.call_tool(tool, {**args, "format": "json"})
        elapsed = time.monotonic() - t0
    assert not res.is_error, res.content[0].text
    from demandscout.models import RunResult

    r = RunResult.model_validate_json(res.content[0].text)
    n = len(r.items) + sum(len(v) for v in r.sections.values())
    assert n >= min_items, r.statuses
    assert r.statuses
    limit = 30 if tool == "sources" else 15
    assert elapsed < limit, f"{tool} took {elapsed:.1f}s"
