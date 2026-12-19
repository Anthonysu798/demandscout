# DemandScout

**Find what to build, check it's worth building, and find your first users — from inside your AI assistant.**

DemandScout is an open-source [MCP](https://modelcontextprotocol.io) server plus ready-made skills. It searches Hacker News, GitHub, Product Hunt, the App Store, Hugging Face, Reddit, X, Indie Hackers, Bluesky, Mastodon and more **in parallel**, and gives your AI linked, dated evidence instead of guesses.

It's for indie developers, side-project builders and anyone stuck on "what should I build?".

Real output of `validate_idea` for "rent receipts and a rent ledger for small Ontario landlords" (December 2026, no API keys, trimmed). Your AI reads this and scores the idea, citing the links:

```text
## Pain points
1. To all who rent out. What apps do you use to track ... — I primarily use excel for cost
   tracking however over the past year got a subscription to "RentRedi" … (reddit_web · #looking_for)
2. [Landlord] Can anyone suggest a basic and free software ... — I think the license is $4 or $5
   as a one time charge … (reddit_web · #looking_for)

## Competitors
1. Rent Ledger: Ontario Landlord — Rent ledger, N4 dates and LTB-ready exports for Ontario
   small landlords (googleplay) <https://play.google.com/store/apps/details?id=com.nlt.rentledger>
2. Rent Receipt Generator — Generate custom rent receipts for any country … (chromestore)
3. Landlord Ledger — helps small landlords organize rental property records, leases, rent,
   receipts … (appstore · 5★, 4 reviews · Free)
```

## What you get

| Tool | What it answers |
|---|---|
| `validate_idea` | Is this idea worth it? Demand, pain points, competitors with prices and ratings, complaints about them, past launches |
| `pain_points` | What do people wish existed? Posts and reviews tagged #wish, #looking_for, #would_pay, #alternative_to, #complaint, #low_review |
| `trending` | What's hot this day / week / month, optionally in a topic |
| `competitors` | Who already does this, with price, rating and review counts |
| `find_users` | Where your first users hang out: communities, live threads, each top subreddit's self-promotion rules, launch directories |
| `read` | One X, Reddit or Hacker News post in full, with its replies, so the AI can quote real people |
| `search` | Everything about a query, from every source at once |
| `sources` | Which sources are ready and what each key unlocks |

**Skills / prompts** (work in Claude, Codex and other clients that load Agent Skills, and as MCP prompts everywhere else):

- `find-an-idea` — asks up to three questions, then finds 10 ideas backed by real posts and scores them.
- `validate-idea` — go / pivot / drop with a scored rubric; every score cites a link.
- `first-100-users` — where to post, in what order, with drafts that respect each community's rules.
- `weekly-brief` — a three-minute weekly summary of your niche.

## Install

You need [uv](https://docs.astral.sh/uv/). Until DemandScout is on PyPI, install it from GitHub:

```bash
uvx --from git+https://github.com/Anthonysu798/demandscout demandscout --version
```

### Claude Code

```bash
claude mcp add --scope user demandscout -- uvx --from git+https://github.com/Anthonysu798/demandscout demandscout
```

Skills: copy the `skills/` folders into `~/.claude/skills/`.

### Claude Desktop, Cursor, Gemini CLI, Windsurf and other JSON-configured clients

Add this to the client's MCP config (`claude_desktop_config.json`, `~/.cursor/mcp.json`, `~/.gemini/settings.json`, …):

```json
{
  "mcpServers": {
    "demandscout": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/Anthonysu798/demandscout", "demandscout"]
    }
  }
}
```

### VS Code

`.vscode/mcp.json`:

```json
{
  "servers": {
    "demandscout": {
      "type": "stdio",
      "command": "uvx",
      "args": ["--from", "git+https://github.com/Anthonysu798/demandscout", "demandscout"]
    }
  }
}
```

### Codex

`~/.codex/config.toml`:

```toml
[mcp_servers.demandscout]
command = "uvx"
args = ["--from", "git+https://github.com/Anthonysu798/demandscout", "demandscout"]
```

### Remote clients (HTTP)

```bash
export DEMANDSCOUT_HTTP_TOKEN="$(openssl rand -hex 32)"
uvx --from git+https://github.com/Anthonysu798/demandscout demandscout serve --http --port 8765
# or: docker build -t demandscout . && docker run -e DEMANDSCOUT_HTTP_TOKEN -p 8765:8765 demandscout
```

Clients connect to `http://<host>:8765/mcp` with the header `Authorization: Bearer <token>`. This mode is for **one person's own use**: the keys and the X spending cap are yours. Don't expose it to the public internet without HTTPS in front of it.

### No MCP? Use the CLI

```bash
demandscout validate "habit tracker for students" --audience "university students"
demandscout pain-points "small landlords" --json
demandscout trending --topic ai --window week
demandscout sources --check
```

## Sources and keys

Works with **zero keys**. Keys and setup unlock more. Run `demandscout sources` to see what you have.

| Source | Used for | How it's reached | Needs |
|---|---|---|---|
| [Hacker News](https://news.ycombinator.com) | trending, search, pain | official API | nothing |
| [GitHub](https://github.com) | trending, search, pain, competitors | official API + trending page (robots.txt checked) | optional `GITHUB_TOKEN` (higher limits) |
| [Product Hunt](https://www.producthunt.com) | trending, search, competitors | RSS/Atom feed | nothing |
| [Apple App Store](https://apps.apple.com) | trending, search, competitors | official API | nothing |
| [Hugging Face](https://huggingface.co) | trending, search | official API | nothing |
| [Stack Overflow](https://stackoverflow.com) | search, pain | official API | optional `STACKEXCHANGE_KEY` (keyless: 300 requests a day) |
| [Mastodon](https://joinmastodon.org) | trending, search, community | official API | nothing |
| [Bluesky](https://bsky.app) | search, pain, community | official API | `BLUESKY_HANDLE` + `BLUESKY_APP_PASSWORD` (free) |
| [Reddit (official API)](https://www.reddit.com) | search, pain, community, read | official API | `REDDIT_CLIENT_ID` + `REDDIT_CLIENT_SECRET` from an existing approved app (Reddit stopped new API access on 2026-10-31 and closes its public API in March 2027) |
| [Reddit archive](https://github.com/ArthurHeitmann/arctic_shift) | community, posting rules, read | Arctic Shift's public API (a free volunteer archive of Reddit; scores lag) | nothing |
| [X (official API)](https://x.com) | search, pain | official API | `X_BEARER_TOKEN` (pay-per-use; capped by `X_DAILY_BUDGET_USD`) |
| [X via x.md](https://mdfromx.com) | search, pain, read | x.md's public API (no key; it reads public X data from its own upstream providers) | nothing; optional `X_MD_URL` for a self-hosted copy, `X_MD_API_KEY` if its maintainer gave you one |
| [Indie Hackers (via web search)](https://www.indiehackers.com) | search, pain | search route | a search provider (SearXNG, Brave, Tavily or Exa) |
| [X / Twitter (via web search)](https://x.com) | search, pain | search route | a search provider (SearXNG, Brave, Tavily or Exa) |
| [Reddit (via web search)](https://www.reddit.com) | search, pain, community | search route | a search provider (SearXNG, Brave, Tavily or Exa) |
| [Google Play (via web search)](https://play.google.com/store/apps) | search, competitors | search route | a search provider (SearXNG, Brave, Tavily or Exa) |
| [Chrome Web Store (via web search)](https://chromewebstore.google.com) | search, competitors | search route | a search provider (SearXNG, Brave, Tavily or Exa) |
| [DEV Community](https://dev.to) | trending, search | official API | nothing |
| [Medium](https://medium.com) | trending, search | RSS/Atom feed | nothing |
| [BetaList](https://betalist.com) | trending, search, competitors | RSS/Atom feed | nothing |
| [npm](https://www.npmjs.com) | trending, search, competitors | official API | nothing |
| [PyPI](https://pypi.org) | trending, search | RSS/Atom feed | nothing |
| [WordPress Plugins](https://wordpress.org/plugins/) | trending, search, competitors | official API | nothing |
| [Replicate](https://replicate.com/explore) | trending | public page (robots.txt checked) | nothing |
| [arXiv](https://arxiv.org) | trending, search | official API | nothing |
| [Semantic Scholar](https://www.semanticscholar.org) | search | official API | optional `SEMANTIC_SCHOLAR_API_KEY` (keyless is heavily rate-limited) |
| [Echo JS](https://www.echojs.com) | trending | official API | nothing |
| [Remote OK](https://remoteok.com) | trending, search | official API | nothing |
| [We Work Remotely](https://weworkremotely.com) | trending, search | RSS/Atom feed | nothing |
| [Juejin (稀土掘金)](https://juejin.cn) | trending | official API | nothing |
| [V2EX](https://www.v2ex.com) | trending | official API | nothing |

Dropped from the original project because they block automated access, retired their free API or served fake data: Lobsters, AlternativeTo, Hashnode, VS Code Marketplace, There's An AI For That, OpenReview, Papers with Code, Gumroad, TrustMRR, CodePen, Nitter-based Twitter.

### The search route (free with SearXNG)

Some sites can't or shouldn't be fetched directly (X, Indie Hackers, Reddit without an approved app, Google Play, Chrome Web Store). DemandScout asks a **search engine** for their public pages instead and returns titles, snippets and links — it never fetches those sites itself.

Free option, a private SearXNG on your machine:

```bash
docker compose -f docker-compose.searxng.yml up -d
export SEARXNG_URL=http://localhost:8888
```

Or set one of `BRAVE_API_KEY`, `TAVILY_API_KEY`, `EXA_API_KEY`.

### Settings

Environment variables, or the same names in lower case in `~/.config/demandscout/config.toml`. To use a `.env` file, set `DEMANDSCOUT_ENV_FILE=/path/to/file` (DemandScout never reads a `.env` from the current folder on its own). See [.env.example](.env.example).

## How it plays fair

DemandScout is built to be safe to run and safe to publish:

- **Official APIs and feeds first**, public pages only where `robots.txt` allows them, otherwise the search route.
- **An honest User-Agent**: `DemandScout/<version> (+https://github.com/Anthonysu798/demandscout)`.
- **Polite**: per-host pacing, retries only on 429/5xx with `Retry-After`, results cached.
- **Never**: fake browsers, proxy rotation, CAPTCHA solving, logging in as you, or hard-coded "trending" data.
- **Spend caps**: the X API costs money; DemandScout stops at `X_DAILY_BUDGET_USD` (default $1/day).
- **Third-party public APIs on their terms**: x.md (5 searches a minute, no bulk collection) and the Arctic Shift archive are called sparingly and cached; DemandScout never fetches x.com or reddit.com pages itself.

## Fast by design

Every tool asks all its sources at once with a per-source timeout (6 s) and an overall budget (8 s). Slow sources are reported as `timeout` and never hold up the answer. Results are cached on disk, and if a source fails, the last good result is shown and marked `stale`. Output is compact markdown by default (`format: "json"` for raw data).

## Develop

```bash
uv sync --extra dev
uv run pytest            # unit + recorded-fixture tests, no network
uv run pytest -m live    # live end-to-end tests
uv run ruff check .
```

Adding a source is one module in `src/demandscout/sources/` and one test with a recorded fixture. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Roadmap

- Google Trends, once Google's official Trends API leaves its closed alpha.
- More app stores and review sources.
- PyPI release (`uvx demandscout`).

## Credits

DemandScout started as a fork of [mcp_server_trending](https://github.com/Talljack/mcp_server_trending) by Talljack (MIT). X posts are read through [x.md](https://mdfromx.com)'s public API. Keyless Reddit reading follows the approach of [reddit-mcp-server](https://github.com/jordanburke/reddit-mcp-server) by Jordan Burke: the [Arctic Shift](https://github.com/ArthurHeitmann/arctic_shift) archive when there are no Reddit API keys. It was rebuilt with a new architecture, new tools and an access policy; the original's history is kept in this repository.

MIT licensed. See [LICENSE](LICENSE).
