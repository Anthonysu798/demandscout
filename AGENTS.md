# DemandScout for AI agents

DemandScout is an MCP server (and CLI) for deciding what to build and who to sell it to. If your client loads MCP servers, use the tools; if it loads Agent Skills, use the workflows in `skills/`; if it does neither, run the CLI (`demandscout <command> --json`) and follow the workflows below.

## Tools

| Tool | Use it to |
|---|---|
| `validate_idea` | Get an evidence pack for one idea: demand, pain points, competitors, complaints, launches |
| `pain_points` | Find unmet needs in a topic (tagged #wish, #looking_for, #would_pay, #alternative_to, #complaint, #low_review) |
| `trending` | See what's hot (optional topic, window day/week/month) |
| `competitors` | See who already does it, with price, rating and reviews |
| `find_users` | Find communities, live discussions, subreddit self-promotion rules and launch directories |
| `read` | Read one X, Reddit or Hacker News post in full with its replies |
| `search` | Search every source in parallel |
| `sources` | See which sources are ready and what keys or setup unlock the rest |

Every result ends with a `Sources:` list showing which sources answered. Cite links from results; never invent evidence. If a source shows `needs_setup`, tell the user what it would add instead of guessing.

## Workflows

- `skills/find-an-idea/SKILL.md` — for "what should I build?"
- `skills/validate-idea/SKILL.md` — for "is this idea worth it?" (contains the scoring rubric)
- `skills/first-100-users/SKILL.md` — for "how do I get users?"
- `skills/weekly-brief/SKILL.md` — for "what's happening in my niche?"

The same workflows are exposed as MCP prompts with the same names.

## Working on this repo

- `uv sync --extra dev`, then `uv run pytest` (unit + recorded-fixture tests) and `uv run ruff check .`.
- Live tests: `uv run pytest -m live`. For the search route, start SearXNG first: `docker compose -f docker-compose.searxng.yml up -d` and set `SEARXNG_URL=http://localhost:8888`.
- One source = one module in `src/demandscout/sources/` plus a test with a recorded fixture. Follow the access policy in `CONTRIBUTING.md`.
