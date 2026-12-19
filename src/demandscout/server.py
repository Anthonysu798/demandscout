"""The MCP server: eight tools plus one prompt per skill. stdio by default, HTTP for remote clients."""

from __future__ import annotations

import hmac
import json
import sys
from pathlib import Path
from typing import Annotated, Literal

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.mcpserver.prompts.base import Prompt
from mcp.types import ToolAnnotations
from pydantic import Field

from . import __version__, tools
from .format import render
from .models import RunResult, Window
from .registry import Context, make_context

MaxItems = Annotated[int, Field(ge=1, le=tools.MAX_ITEMS)]
Region = Annotated[str | None, Field(description="Two-letter country code for app stores, e.g. us, gb, ca")]

Format = Literal["compact", "json"]

INSTRUCTIONS = (
    "DemandScout helps decide what to build and who to sell it to. Start with `validate_idea` for "
    "a specific idea, `pain_points` to find unmet needs in a topic, `trending` for what's hot, "
    "`competitors` for who already does it, and `find_users` for where the first users are (with "
    "subreddit self-promotion rules). `read` opens an X, Reddit or Hacker News link in full with "
    "its replies. Every result has links: cite them. `sources` shows which sources are ready and "
    "what keys unlock."
)

READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=True, destructive_hint=False)


def skills_dir() -> Path:
    packaged = Path(__file__).parent / "skills"
    return packaged if packaged.is_dir() else Path(__file__).resolve().parents[2] / "skills"


def _front_matter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---"):
        return {}, text
    head, _, body = text[3:].partition("\n---")
    meta = {}
    for line in head.strip().splitlines():
        key, sep, value = line.partition(":")
        if sep:
            meta[key.strip()] = value.strip().strip('"')
    return meta, body.lstrip("\n")


def skill_prompts() -> list[dict[str, str]]:
    out = []
    base = skills_dir()
    for path in sorted(base.glob("*/SKILL.md")):
        meta, body = _front_matter(path.read_text())
        out.append({
            "name": meta.get("name", path.parent.name),
            "description": meta.get("description", ""),
            "body": body,
        })
    return out


def _prompt_fn(body: str):
    def prompt(details: str = "") -> str:
        """Run this workflow. `details`: the idea, topic or niche, plus anything else useful."""
        extra = f"\n\n## What the user gave you\n\n{details.strip()}\n" if details.strip() else ""
        return body + extra

    return prompt


def build_server(ctx: Context | None = None) -> MCPServer:
    server = MCPServer(
        name="demandscout", title="DemandScout", version=__version__,
        instructions=INSTRUCTIONS, website_url="https://github.com/Anthonysu798/demandscout",
    )
    holder: dict[str, Context] = {}
    if ctx is not None:
        holder["ctx"] = ctx

    def get_ctx() -> Context:
        if "ctx" not in holder:
            holder["ctx"] = make_context()
        return holder["ctx"]

    async def answer(coro, fmt: Format, title: str, status_only: bool = False) -> str:
        try:
            result: RunResult = await coro
        except ValueError as exc:
            raise ToolError(str(exc)) from exc
        return render(result, fmt, title=title, status_only=status_only)

    @server.tool(annotations=READ_ONLY)
    async def trending(topic: str | None = None, window: Window = "week",
                       sources: list[str] | None = None, max_items: MaxItems = 20,
                       region: Region = None, format: Format = "compact") -> str:
        """What's hot right now across Hacker News, GitHub, Product Hunt, Hugging Face, app stores
        and more. Optional topic filter and time window (day/week/month)."""
        return await answer(tools.trending(get_ctx(), sources, topic, window, max_items, region), format,
                            f"Trending{f': {topic}' if topic else ''}")

    @server.tool(annotations=READ_ONLY)
    async def search(query: str, sources: list[str] | None = None, max_items: MaxItems = 20,
                     format: Format = "compact") -> str:
        """Search every source in parallel for a query; returns linked, dated results."""
        return await answer(tools.search(get_ctx(), query, sources, max_items), format,
                            f"Search: {query}")

    @server.tool(annotations=READ_ONLY)
    async def pain_points(topic: str, sources: list[str] | None = None, max_items: MaxItems = 30,
                          format: Format = "compact") -> str:
        """Find unmet needs about a topic: posts and reviews saying "I wish there was…", "is there
        an app…", "I'd pay for…", "alternative to…", complaints and 1–2 star reviews, each tagged."""
        return await answer(tools.pain_points(get_ctx(), topic, sources, max_items), format,
                            f"Pain points: {topic}")

    @server.tool(annotations=READ_ONLY)
    async def validate_idea(idea: str, audience: str | None = None, region: Region = None,
                            max_items: MaxItems = 15, format: Format = "compact") -> str:
        """Evidence pack for an idea: demand, pain points, competitors with prices and ratings,
        complaints about them, and past launches. Score it with the validate-idea prompt's rubric."""
        return await answer(tools.validate_idea(get_ctx(), idea, audience, region, max_items),
                            format, f"Validate: {idea}")

    @server.tool(annotations=READ_ONLY)
    async def competitors(idea: str, max_items: MaxItems = 20, format: Format = "compact") -> str:
        """Who already does this: apps, products, extensions and repos with price, rating and
        review counts where available."""
        return await answer(tools.competitors(get_ctx(), idea, max_items), format,
                            f"Competitors: {idea}")

    @server.tool(annotations=READ_ONLY)
    async def find_users(idea: str, audience: str | None = None, max_items: MaxItems = 20,
                         format: Format = "compact") -> str:
        """Where the first users are: communities and hashtags with activity, live discussions,
        the self-promotion rules of the top subreddits, and launch directories."""
        return await answer(tools.find_users(get_ctx(), idea, audience, max_items), format,
                            f"Find users: {idea}")

    @server.tool(annotations=READ_ONLY)
    async def read(url: str, max_items: MaxItems = 20, format: Format = "compact") -> str:
        """Read one post in full with its replies or comments, to quote real people: an X post
        (x.com/<user>/status/<id>), a Reddit post (reddit.com/r/<sub>/comments/<id>) or a Hacker
        News item (news.ycombinator.com/item?id=<id>). Use it on the best links other tools return."""
        return await answer(tools.read(get_ctx(), url, max_items), format, f"Read: {url}")

    @server.tool(name="sources", annotations=READ_ONLY)
    async def sources_tool(check: bool = False, max_items: MaxItems = tools.MAX_ITEMS,
                           format: Format = "compact") -> str:
        """List every source with its status, what it's used for and what key or setup it needs.
        check=true tests each source live (takes a few seconds)."""
        return await answer(tools.sources_status(get_ctx(), check, max_items), format, "Sources",
                            status_only=True)

    for p in skill_prompts():
        server.add_prompt(
            Prompt.from_function(_prompt_fn(p["body"]), name=p["name"],
                                 description=p["description"])
        )
    return server


class BearerAuth:
    """ASGI middleware: every HTTP request needs `Authorization: Bearer <token>`."""

    def __init__(self, app, token: str):
        self.app = app
        self.expected = f"Bearer {token}".encode()

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            given = dict(scope.get("headers") or []).get(b"authorization", b"")
            if not hmac.compare_digest(given, self.expected):
                body = json.dumps({"error": "missing or wrong bearer token"}).encode()
                await send({"type": "http.response.start", "status": 401,
                            "headers": [(b"content-type", b"application/json"),
                                        (b"www-authenticate", b"Bearer")]})
                await send({"type": "http.response.body", "body": body})
                return
        await self.app(scope, receive, send)


def http_app(ctx: Context | None = None, host: str = "127.0.0.1"):
    ctx = ctx or make_context()
    token = ctx.settings.http_token
    if not token:
        sys.stderr.write(
            "DemandScout refuses to serve HTTP without a token. "
            "Set DEMANDSCOUT_HTTP_TOKEN to a long random string.\n"
        )
        raise SystemExit(2)
    app = build_server(ctx).streamable_http_app(host=host)
    return BearerAuth(app, token)


def serve_stdio() -> None:
    build_server().run("stdio")


def serve_http(host: str = "127.0.0.1", port: int = 8765) -> None:
    import uvicorn

    uvicorn.run(http_app(host=host), host=host, port=port, log_level="warning")
