"""Command line: `demandscout` runs the MCP server; subcommands run tools directly."""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys
from collections.abc import Sequence

from . import __version__, tools
from .format import render
from .registry import make_context


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="demandscout",
        description="Find what to build, validate it and find your first users. "
        "With no command, runs the MCP server over stdio.",
    )
    p.add_argument("--version", action="version", version=f"demandscout {__version__}")
    sub = p.add_subparsers(dest="cmd")

    s = sub.add_parser("serve", help="run the MCP server (stdio, or --http)")
    s.add_argument("--http", action="store_true", help="Streamable HTTP (needs DEMANDSCOUT_HTTP_TOKEN)")
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=8765)

    def tool(name: str, arg: str | None, help_: str) -> argparse.ArgumentParser:
        t = sub.add_parser(name, help=help_)
        if arg:
            t.add_argument(arg)
        t.add_argument("--max", type=int, default=20, dest="max_items")
        t.add_argument("--json", action="store_true")
        return t

    t = tool("trending", None, "what's hot now")
    t.add_argument("--topic")
    t.add_argument("--window", choices=["day", "week", "month"], default="week")
    t.add_argument("--sources")
    t.add_argument("--region", help="two-letter country code for app stores")
    tool("search", "query", "search every source").add_argument("--sources")
    tool("pain-points", "topic", "unmet needs about a topic").add_argument("--sources")
    v = tool("validate", "idea", "evidence pack for an idea")
    v.add_argument("--audience")
    v.add_argument("--region")
    tool("competitors", "idea", "who already does this")
    tool("find-users", "idea", "where the first users are").add_argument("--audience")
    tool("read", "url", "read an X, Reddit or Hacker News post with its replies")
    src = tool("sources", None, "list sources and what they need")
    src.add_argument("--check", action="store_true")
    src.set_defaults(max_items=tools.MAX_ITEMS)
    d = sub.add_parser("doctor", help="test every source live; exit 1 if any errors")
    d.add_argument("--json", action="store_true")
    return p


def _split(value: str | None) -> list[str] | None:
    return [x.strip() for x in value.split(",") if x.strip()] if value else None


async def _run(args: argparse.Namespace) -> tuple[str, int]:
    ctx = make_context()
    try:
        n = getattr(args, "max_items", 20)
        match args.cmd:
            case "trending":
                r = await tools.trending(ctx, _split(args.sources), args.topic, args.window, n,
                                        args.region)
            case "search":
                r = await tools.search(ctx, args.query, _split(args.sources), n)
            case "pain-points":
                r = await tools.pain_points(ctx, args.topic, _split(args.sources), n)
            case "validate":
                r = await tools.validate_idea(ctx, args.idea, args.audience, args.region, n)
            case "competitors":
                r = await tools.competitors(ctx, args.idea, n)
            case "find-users":
                r = await tools.find_users(ctx, args.idea, args.audience, n)
            case "read":
                r = await tools.read(ctx, args.url, n)
            case "sources":
                r = await tools.sources_status(ctx, args.check, n)
            case "doctor":
                r = await tools.sources_status(ctx, check=True)
                code = 1 if any(s.status == "error" for s in r.statuses) else 0
                return render(r, "json" if args.json else "compact", status_only=True), code
        fmt = "json" if args.json else "compact"
        return render(r, fmt, status_only=args.cmd == "sources"), 0
    finally:
        await ctx.http.aclose()


def quiet_libraries() -> None:
    """httpx logs every request at INFO; that floods MCP client logs."""
    for name in ("httpx", "httpcore"):
        logging.getLogger(name).setLevel(logging.WARNING)


def main(argv: Sequence[str] | None = None) -> int:
    quiet_libraries()
    args = _parser().parse_args(argv)
    if args.cmd is None:
        from .server import serve_stdio

        serve_stdio()
        return 0
    if args.cmd == "serve":
        from .server import serve_http, serve_stdio

        serve_http(args.host, args.port) if args.http else serve_stdio()
        return 0
    try:
        out, code = asyncio.run(_run(args))
    except ValueError as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 2
    sys.stdout.write(out if out.endswith("\n") else out + "\n")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
