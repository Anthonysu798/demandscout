# Contributing

Thanks for helping. The most useful contributions are new sources, fixes to sources that broke, and better skills.

## Setup

```bash
uv sync --extra dev
uv run pytest
uv run ruff check .
```

## Adding a source

1. Create `src/demandscout/sources/<name>.py` with one `Source` subclass. Copy the shape of `hackernews.py`.
2. Declare `name`, `title`, `homepage`, `capabilities`, `via` (`api`, `feed`, `page` or `search`), `ttl`, and `setup_hint` if it needs a key.
3. Implement only the operations your capabilities declare: `trending`, `search`, `pain`, `competitors`, `communities`.
4. Record a small fixture (≤ 5 items, no secrets) in `tests/fixtures/<name>/` and write `tests/sources/test_<name>.py` with respx: one happy-path test and one bad-payload test.
5. Register the class in `src/demandscout/sources/__init__.py`.
6. Run it live once: `uv run demandscout search "habit tracker" --sources <name>`.

## Access policy (required for every source)

- Use an official API or feed when one exists.
- Fetch public pages only where `robots.txt` allows it (`check_robots=True` for `page` and `feed` sources). Following RFC 9309, a missing robots.txt (4xx) means no rules, and one that errors (5xx) or cannot be reached means stay away until it answers.
- All requests go through `ctx.http`, which sends the honest DemandScout User-Agent, paces requests per host and handles `Retry-After`.
- If a site blocks automated access, use the search route (`websearch.py`) instead of fetching it.
- No fake browsers, proxy rotation, CAPTCHA solving, logging in as a user, scraping behind a login, or hard-coded result data.
- Paid APIs need a spending cap.

Pull requests that work around a site's blocks will be closed.

## Skills

Skills live in `skills/<name>/SKILL.md` and are also served as MCP prompts. Keep them short, tool-driven, and insist on links for every claim.
