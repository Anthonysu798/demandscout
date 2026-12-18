# DemandScout: design

Date: 2026-12-17 · Status: draft for approval

## 1. Why this exists

Indie developers, and anyone panicking about what to build, need answers to three questions:
**What are people asking for? Is anyone already doing it, and do they make money? Where are my first users?**

Today they answer them by hand across Hacker News, Product Hunt, Reddit, X, Indie Hackers, app stores and Google, the way the "50 app ideas" sheet was built. This project turns that into one open-source MCP server plus ready-made skills, so any AI assistant can do the research in seconds, with evidence and links.

It starts as a fork of [Talljack/mcp_server_trending](https://github.com/Talljack/mcp_server_trending) (MIT, abandoned since 2025-12-04), renamed and published on the owner's GitHub.

## 2. Goals, non-goals, anti-goals

**Goals**
- One install works in any MCP client: Claude (Code/Desktop), ChatGPT, Cursor, Codex, Gemini CLI, VS Code, Windsurf and others.
- Answers the three questions above with real, dated, linked evidence.
- Fast: a cross-source search returns within ~8 seconds, with partial results if some sources are slow.
- Small surface: about 7 tools instead of 68.
- Works with zero keys; gets better with free or paid keys the user adds.
- Skills that chain the tools into workflows a beginner can run with one sentence.
- Easy for contributors: one file per source, a test per source, a weekly health check.

**Non-goals (v1)**
- A hosted SaaS, accounts or billing.
- A web UI or dashboard.
- Storing history or trends over time beyond the cache.
- Keyword search-volume data (needs paid SEO APIs; can be a later plugin).

**Anti-goals: what makes this a failure even if it works**
- **Getting around blocks.** No bot-detection evasion: no browser-fingerprint spoofing, residential-proxy rotation, CAPTCHA solving, fake logins or pretending to be a human browser. Indie Hackers' robots.txt explicitly disallows ClaudeBot, GPTBot, PerplexityBot and other AI agents; X's terms forbid scraping and X enforces them. A public repo under the owner's name that does this risks takedown, bans of the owner's accounts and legal letters, and it breaks every time the site changes. Section 4 gives a legitimate route to each blocked source instead.
- **Fake data.** No hard-coded "curated" lists presented as trending (the original does this for Chrome, CodePen and Medium). If a source fails, the result says so.
- **Silent failures.** Every response lists which sources answered, which failed and why.
- **Token bloat.** Results are compact by default.

## 3. Approaches considered

| | A. Fork and clean up in place | **B. Fork, then reshape step by step (picked)** | C. Fresh rewrite (TypeScript) |
|---|---|---|---|
| Summary | Rename, patch bugs, keep 68 tools | Fork for history and license credit; keep working fetchers; replace the server layer, tools, cache and HTTP layer; add new sources | Start over |
| Trade-off | Cheapest, but keeps the 2,700-line server, sequential search and fake data | About a third of a rewrite's cost; clean result | Rewrites ~40 scrapers for no user gain |

Picked B in conversation: rewriting the scrapers is wasted effort; the value is the new layer on top. The health test (2026-12-17) found 22 of 68 tools working, 15 broken by one serialization bug, 5 returning fake data, 4 needing setup and 22 dead or blocked.

## 4. Sources and how each is reached

### Access policy (applies to every source)
1. Prefer an official API or feed. Then public pages that robots.txt allows. Then the **search route** (below).
2. Send an honest User-Agent: `DemandScout/<version> (+<repo URL>)`.
3. Respect robots.txt, rate limits and `Retry-After`. One polite request rate per host.
4. Never log in as a user, never solve CAPTCHAs, never rotate IPs to dodge limits.
5. Every item carries `source`, `url`, `fetched_at` and `via` (`api`, `feed`, `page`, `search`).

### The search route
For sites that block direct access, query a **web search provider** for public pages that the search engine has already indexed, e.g. `site:indiehackers.com "MRR" habit tracker` or `site:x.com "I wish there was an app"`. Return title, snippet, date and link; **never fetch the blocked page itself**.
Providers are pluggable; the user brings a key: Brave Search API, Tavily, Exa, or a self-hosted SearXNG instance (no key). With no provider configured, these sources show as "needs setup" in `sources`.

### Blocked or broken sources
| Source | Problem today | Route in v1 |
|---|---|---|
| X / Twitter | Nitter mirrors are gone; scraping is against X's terms | 1) Official X API, bring your own key, pay-per-use (about $0.005 per post read in 2026), with a daily spend cap in config, default $1. 2) Search route for `site:x.com`. 3) Bluesky (free account + app password; public search needs auth) and Mastodon public hashtag timelines (#buildinpublic, #indiehackers) as free, open alternatives where many indie devs post |
| Indie Hackers | Firebase API returns 401; robots.txt disallows AI agents | Search route only (titles, snippets, links). No page fetches |
| Gumroad (×5) | Discover returns empty, creator 404 | Builder checks whether a public JSON or feed endpoint exists and is allowed; otherwise search route |
| There's An AI For That | 403 | Drop. Product Hunt (AI topic) and Hugging Face Spaces trending cover AI tools |
| Chrome Web Store, CodePen, Medium | Fake hard-coded data | Delete fakes. Medium: public RSS (`medium.com/feed/tag/<tag>`). Chrome: search route. CodePen: drop |
| Hashnode (×2) | JSON parse error | Public GraphQL API (`gql.hashnode.com`) |
| Papers with Code (×3) | Site sunset in 2025 | Replace with Hugging Face daily papers |
| npm | 400: empty search text | Fix query; require a keyword |
| Semantic Scholar | Rate-limited | Works keyless at low rate; optional free key |
| OpenReview | 403 | Drop (research, not core to this audience) |
| TrustMRR | Needs Playwright browser | Builder checks its terms. If fetching public pages is allowed, use plain HTTP; otherwise drop. Remove Playwright entirely |
| Lobsters, EchoJS, BetaList, AlternativeTo, Replicate, We Work Remotely | "not JSON serializable" | Fix with the shared output model (section 6) |

### New sources
| Source | Access | Used for |
|---|---|---|
| Reddit | User's own approved OAuth app (free tier is non-commercial, needs Reddit's approval since late 2025); otherwise search route `site:reddit.com` | Pain points, communities |
| HN Algolia search | Open API (tested OK) | Pain-point comments, Show HN launches |
| Apple App Store | iTunes Search API + top-charts RSS + customer-reviews RSS (tested OK) | Competitors, pricing, complaints in reviews |
| Google Play | Search route | Competitors |
| Google Trends | Official API only (alpha; works if the user is an approved tester). No scraping of the website | Demand over time |
| GitHub issues | GitHub search API (optional token) | Feature requests in popular repos |
| Bluesky, Mastodon | As above | Build-in-public chatter |
| Stack Exchange | Existing fetcher | Developer pain points |

Sources kept as they are (tested OK): GitHub trending, Hacker News, Product Hunt (RSS), Dev.to, Hugging Face, ModelScope, Juejin, V2EX, Stack Overflow, awesome lists, VS Code, PyPI, WordPress, Remote OK, arXiv.

## 5. Tools (MCP surface)

About 7 tools. Every tool accepts `max_items` (default 20) and `format` (`compact` default, or `json`).

| Tool | Input | Output |
|---|---|---|
| `trending` | `sources?` (default: a balanced set), `topic?`, `window` (day/week/month), `region?` | What's hot now, merged and ranked |
| `search` | `query`, `sources?` | Matches across all sources, in parallel |
| `pain_points` | `topic` or `audience` | Posts and reviews with phrases like "I wish there was", "is there a tool", "I'd pay for", "alternative to", 1–2 star reviews; a flat list tagged by phrase type (the skill groups by theme) |
| `validate_idea` | `idea`, `audience?`, `region?` | Evidence pack: demand signals, competitors with prices and ratings, complaints about them, launch history; plus raw signal counts. No made-up score: the calling AI scores, guided by the skill |
| `competitors` | `idea` or `product name` | App Store, Product Hunt, AlternativeTo, GitHub, Chrome (search route): name, price, rating, review count, link |
| `find_users` | `idea`, `audience?` | Where the audience gathers: subreddits, Bluesky/Mastodon tags, HN, Product Hunt topics, launch directories, with evidence of activity |
| `sources` | none | Every source: status (ok / needs key / needs setup / failing), last health check, what a key unlocks |

The ~40 old per-site tools collapse into the `sources` parameter of `trending` and `search`.

## 6. How it's built

- **Language:** Python 3.11+, the official `mcp` SDK (FastMCP API), `httpx` with HTTP/2, `pydantic` models.
- **One shared item model** (`Item`: title, url, source, via, date, engagement, snippet, extra) that every fetcher returns. This removes the "not JSON serializable" class of bug.
- **Source plugin interface:** one module per source with `name`, `capabilities` (trending / search / pain_points / competitors), `requires` (keys), `fetch(...) -> list[Item]`, and a `health()` probe.
- **Parallel by default:** `asyncio.gather` across sources with a per-source timeout (default 6 s) and an overall budget (default 8 s). Late sources are reported as `timeout`, never block the answer.
- **Disk cache:** SQLite in the user cache directory, TTL per source (e.g. 15 min for HN, 6 h for app charts), stale-while-revalidate. Survives restarts.
- **HTTP layer:** one shared client, per-host rate limits, retries only on 429/5xx with `Retry-After`, honest User-Agent, robots.txt check cached per host.
- **No Playwright, no browser.**
- **Transports:** stdio (local) and Streamable HTTP (for ChatGPT and other remote clients; self-hosted, e.g. Docker).
- **CLI:** the same functions as a command (`demandscout search "habit tracker" --json`) so non-MCP agents and scripts can use it.
- **Config:** `.env` or `~/.config/demandscout/config.toml`: keys per source, X daily spend cap, search provider, default region.
- **Compact output:** default is a short markdown list per item (title, one-line snippet, source, date, link, engagement). Responses also list per-source status.

## 7. Skills

Shipped in `skills/` in the standard Agent Skills format (`SKILL.md` per folder), plus an `AGENTS.md` so tools without skill support get the same guidance.

| Skill | What it does |
|---|---|
| `find-an-idea` | Asks 2–3 questions (skills, time, audience), runs `trending` + `pain_points`, returns 10 ideas with evidence and a transparent score |
| `validate-idea` | Runs `validate_idea` + `competitors`, scores demand, competition, ability to charge and build effort, and gives a go / pivot / drop call with reasons |
| `first-100-users` | Runs `find_users`, writes a launch plan: where to post, in what order, draft posts per community following each community's rules |
| `weekly-brief` | A short weekly trend report for a chosen niche |

Scoring lives in the skills, written as a rubric, so the AI explains every score and users can change the rubric.

## 8. Quality

- Per-source tests against recorded responses (no network in CI).
- `demandscout doctor`: live health check of every source; also powers the `sources` tool.
- A scheduled GitHub Action runs `doctor` weekly and opens an issue listing broken sources.
- Contributor guide: how to add a source in one file, with the access policy as a checklist.

## 9. Release

- Fork Talljack/mcp_server_trending to the owner's GitHub, rename the repo and package, keep the MIT license with the original copyright line and add the owner's.
- Publish to PyPI so `uvx demandscout` works; a Docker image for the HTTP transport.
- README with one-line install snippets for each major MCP client, and a "what each key unlocks" table.

## 10. Build order

1. Fork, rename, shared `Item` model, fix the 15 serialization failures, delete fakes and dead sources.
2. New server layer: 7 tools, parallel search, disk cache, HTTP layer, compact output, `sources` + `doctor`.
3. New open sources: HN Algolia, App Store, Bluesky, Mastodon, Hugging Face papers, Hashnode GraphQL, Medium RSS.
4. Search route + providers; X API and Reddit adapters (bring your own key).
5. `pain_points`, `validate_idea`, `competitors`, `find_users`.
6. Skills, CLI, HTTP transport, README, PyPI, weekly health check.

## 11. Calls made after the builder review (the owner can override)

1. **Zero keys means the open sources only.** With no keys, `pain_points`, `competitors` and `find_users` use HN Algolia, App Store (search, charts, reviews), Bluesky*, Mastodon, Stack Exchange, GitHub, Product Hunt and Hugging Face. The search route (X, Indie Hackers, Reddit, Google Play, Chrome) is an add-on, not core. No public SearXNG instances: most forbid automated use. The repo ships a one-command `docker compose` SearXNG setup for people who want the search route free. The README says plainly what each key or setup unlocks. (*Bluesky needs a free account and app password.)
2. **`pain_points` returns a flat list; the skill groups it.** Each item is tagged with the phrase type it matched (`wish`, `looking_for`, `would_pay`, `alternative_to`, `complaint`, `low_review`) and its source. No clustering or embeddings on the server, and no MCP sampling.
3. **The HTTP transport is single-user self-hosting.** One person runs it for their own clients, protected by a bearer token from config. Keys and the X spend cap belong to whoever hosts it. No multi-user auth or OAuth in v1; the README warns against exposing it publicly.
4. **Release early, then add.** First PyPI release (0.2.0) after build steps 1–2: the cleaned-up fork with the new 7-tool server. Each later step is a minor release. The 68 old tools are gone from 0.2.0 on.
5. **Skills ship as MCP prompts too.** Each `SKILL.md` workflow is also exposed as an MCP prompt, so clients that don't load skills (ChatGPT, Cursor and others) still get the workflows.

## 12. Open: the owner decides
- Name chosen: DemandScout (free on PyPI and GitHub as of 2026-12-17).

## 13. Left to the builder
- Exact TTLs, timeouts and default source sets.
- Which search provider is the first one wired up.
- Whether Gumroad and TrustMRR have an allowed access path (check terms; drop if not).
- Phrase lists for pain-point mining.
