# DemandScout v0.2 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the 68-tool `mcp_server_trending` fork with `demandscout`: 7 fast MCP tools, honest source access, skills, CLI, tests.

**Architecture:** A new package `src/demandscout/`. Each source is one module that implements a small `Source` interface and returns `Item`s. A runner fans out to sources in parallel with per-source timeouts and an SQLite cache. Seven tools compose runner calls; a thin MCP server (mcp 2.x `MCPServer`) and a CLI expose them. The old package is deleted at the end (git history keeps it).

**Tech Stack:** Python ≥3.11, `mcp>=2.3,<3` (`mcp.server.mcpserver.MCPServer`, `mcp.Client`), `httpx[http2]`, `pydantic>=2`, `beautifulsoup4`, `feedparser`, `platformdirs`, `uvicorn`; dev: `pytest`, `pytest-asyncio`, `respx`, `ruff`. Build: hatchling. Run: `uv`.

**Spec:** `docs/superpowers/specs/2026-12-17-demandscout-design.md`

## Global Constraints

- Package and CLI name `demandscout`; console script `demandscout = "demandscout.cli:main"`.
- User-Agent exactly: `DemandScout/<version> (+https://github.com/Anthonysu798/demandscout)`.
- Exactly 7 MCP tools: `trending`, `search`, `pain_points`, `validate_idea`, `competitors`, `find_users`, `sources`.
- Every tool takes `max_items` (default 20) and `format` (`"compact"` default | `"json"`).
- Per-source timeout default 6 s; overall budget default 8 s.
- No Playwright, no browser automation, no proxy rotation, no CAPTCHA solving, no logins other than official API auth. No hard-coded "trending" data.
- Every `Item` has `source`, `url`, `fetched_at`, `via` ∈ {`api`,`feed`,`page`,`search`}.
- Respect robots.txt for every `via="page"` and `via="feed"` request.
- X API: $0.005 per post read; daily cap from `X_DAILY_BUDGET_USD`, default `1.0`.
- HTTP transport: bearer token `DEMANDSCOUT_HTTP_TOKEN` required; refuse to start without it.
- LICENSE keeps "Copyright (c) 2025 Talljack" and adds "Copyright (c) 2026 Anthony Su".
- Google Trends: not shipped in v0.2 (official API is alpha, no public endpoint to code against); README lists it as planned.

## Review Focus

1. **Every source down or unconfigured** (no network, no keys): tools must return a readable answer listing each source's status, never an exception. → test in Task 6 and Task 8.
2. **Malformed or partial upstream payloads** (missing fields, HTML instead of JSON): a source returns fewer items or an `error` status; other sources unaffected. → test in Task 6 (fake source raising `ValueError`) and per-source "bad payload" test in Tasks 9–11.
3. **Unicode and very long text** (Chinese titles from Juejin/V2EX, 5 KB review bodies): compact output truncates snippets to 200 chars on a character boundary and stays valid. → test in Task 2.
4. **Empty or junk query** (`""`, whitespace, 500-char idea): tools reject empty input with a clear message and clip long input to 200 chars before sending upstream. → test in Task 8.
5. **Spend cap reached / 429 storms**: X source stops calling once the day's budget would be exceeded; 429 with `Retry-After` > remaining budget yields `timeout`/`rate_limited`, not a hang. → tests in Task 5 and Task 11.

---

## File structure

```
src/demandscout/
  __init__.py        __version__ = "0.2.0"
  models.py          Item, SourceStatus, RunResult, Capability, Window
  format.py          render(result, fmt) -> str
  config.py          Settings.load()
  cache.py           Store (SQLite): cache, spend, health
  http.py            Http (shared httpx client, robots, retries, per-host pacing)
  registry.py        Source base, Context, all_sources(), run()
  pain.py            phrase patterns, classify(), queries_for(topic)
  tools.py           the 7 tool functions (pure async, no MCP types)
  server.py          build_server(ctx) -> MCPServer; serve_stdio(); serve_http()
  cli.py             main()
  skills/            (copied into wheel from repo-root skills/ via hatch force-include)
  sources/
    __init__.py      SOURCE_CLASSES list
    hackernews.py appstore.py bluesky.py mastodon.py huggingface.py github.py
    stackexchange.py producthunt.py devto.py hashnode.py medium.py npm.py pypi.py
    vscode.py wordpress.py remoteok.py weworkremotely.py arxiv.py semanticscholar.py
    lobsters.py echojs.py betalist.py alternativeto.py replicate.py juejin.py v2ex.py
    websearch.py  (providers + search-route sources)  x.py  reddit.py
skills/<find-an-idea|validate-idea|first-100-users|weekly-brief>/SKILL.md
AGENTS.md  README.md  Dockerfile  docker-compose.searxng.yml  searxng/settings.yml
.github/workflows/ci.yml  .github/workflows/doctor.yml
tests/unit/...  tests/sources/...  tests/fixtures/<source>/...  tests/e2e/...
```

---

### Task 1: Scaffold the new package

**Files:** Modify `pyproject.toml` (rewrite), `LICENSE`; Create `src/demandscout/__init__.py`, `tests/unit/test_version.py`, `tests/conftest.py` (rewrite).

**Interfaces:** Produces `demandscout.__version__ == "0.2.0"`.

- [ ] Step 1: Test `test_version`: `import demandscout; assert demandscout.__version__ == "0.2.0"`.
- [ ] Step 2: Rewrite `pyproject.toml`: hatchling, name `demandscout`, version from `src/demandscout/__init__.py`, `requires-python=">=3.11"`, deps per Tech Stack, `[project.optional-dependencies] dev`, script per Global Constraints, `[tool.hatch.build.targets.wheel] packages=["src/demandscout"]`, force-include `skills` → `demandscout/skills`, pytest `asyncio_mode="auto"`, markers `live: hits the network`, default `addopts = "-m 'not live'"`, ruff line-length 100. URLs → Anthonysu798/demandscout.
- [ ] Step 3: `uv sync --extra dev` then `uv run pytest tests/unit/test_version.py -v` → PASS.
- [ ] Step 4: LICENSE: add second copyright line. Commit `chore: scaffold demandscout package`.

### Task 2: Models and output formatting

**Files:** Create `src/demandscout/models.py`, `src/demandscout/format.py`, `tests/unit/test_models_format.py`.

**Interfaces (Produces):**
- `class Capability(StrEnum)`: `TRENDING, SEARCH, PAIN, COMPETITORS, COMMUNITY`.
- `Window = Literal["day","week","month"]`.
- `class Item(BaseModel)`: `title: str`, `url: str`, `source: str`, `via: Literal["api","feed","page","search"]`, `fetched_at: datetime` (default now UTC), `published: datetime | None = None`, `snippet: str | None = None`, `author: str | None = None`, `engagement: dict[str, float] = {}`, `tags: list[str] = []`, `extra: dict[str, Any] = {}`.
- `class SourceStatus(BaseModel)`: `source: str`, `status: Literal["ok","empty","error","timeout","needs_setup","rate_limited","blocked","stale"]`, `count: int = 0`, `ms: int = 0`, `message: str | None = None`.
- `class RunResult(BaseModel)`: `items: list[Item]`, `statuses: list[SourceStatus]`, `sections: dict[str, list[Item]] = {}`, `notes: list[str] = []`.
- `render(result: RunResult, fmt: Literal["compact","json"] = "compact", title: str | None = None) -> str`.

- [ ] Step 1: Tests:
  - `test_render_compact_line`: item with engagement `{"points": 120, "comments": 30}` renders a line containing `**Title**`, `hackernews`, `120 points`, the URL.
  - `test_render_truncates_unicode`: 5,000-char Chinese snippet → rendered snippet ≤ 201 chars and ends with `…`.
  - `test_render_json_roundtrip`: `RunResult.model_validate_json(render(r, "json"))` equals `r`.
  - `test_render_lists_statuses`: footer contains `Sources:` and each `source: status (count)`; a `needs_setup` status shows its message.
  - `test_render_sections`: sections render as `## <name>` headings in insertion order.
- [ ] Step 2: Run → FAIL. Step 3: Implement. Step 4: Run → PASS. Step 5: Commit `feat: item model and compact renderer`.

### Task 3: Settings

**Files:** Create `src/demandscout/config.py`, `tests/unit/test_config.py`.

**Interfaces (Produces):** `@dataclass(frozen=True) class Settings` with fields (env name in brackets): `github_token` [GITHUB_TOKEN], `x_bearer_token` [X_BEARER_TOKEN], `x_daily_budget_usd: float = 1.0` [X_DAILY_BUDGET_USD], `reddit_client_id` [REDDIT_CLIENT_ID], `reddit_client_secret` [REDDIT_CLIENT_SECRET], `bluesky_handle` [BLUESKY_HANDLE], `bluesky_app_password` [BLUESKY_APP_PASSWORD], `mastodon_instance: str = "https://mastodon.social"` [MASTODON_INSTANCE], `search_provider: str | None` [SEARCH_PROVIDER: brave|tavily|exa|searxng], `brave_api_key` [BRAVE_API_KEY], `tavily_api_key` [TAVILY_API_KEY], `exa_api_key` [EXA_API_KEY], `searxng_url` [SEARXNG_URL], `semantic_scholar_api_key` [SEMANTIC_SCHOLAR_API_KEY], `http_token` [DEMANDSCOUT_HTTP_TOKEN], `cache_dir: Path` [DEMANDSCOUT_CACHE_DIR, default `platformdirs.user_cache_path("demandscout")`], `region: str = "us"` [DEMANDSCOUT_REGION], `source_timeout: float = 6.0`, `budget: float = 8.0`. `Settings.load(env: Mapping[str,str] | None = None, config_file: Path | None = None) -> Settings`: precedence env > `~/.config/demandscout/config.toml` (lower-case keys) > defaults; also reads `.env` in CWD. If `search_provider` unset, infer from the first key present (searxng_url, brave, tavily, exa).

- [ ] Tests: `test_env_overrides_file`, `test_defaults`, `test_infer_search_provider` (only `TAVILY_API_KEY` set → `"tavily"`), `test_budget_parsed_as_float`. Implement, pass, commit `feat: settings`.

### Task 4: SQLite store

**Files:** Create `src/demandscout/cache.py`, `tests/unit/test_cache.py`.

**Interfaces (Produces):** `class Store(path: Path)` with `get(key) -> tuple[Any, bool] | None` (value, is_fresh), `set(key, value, ttl: int)`, `add_spend(service: str, usd: float)`, `spent_today(service: str) -> float` (UTC day), `record_health(statuses: list[SourceStatus])`, `last_health() -> dict[str, SourceStatus]`. Values stored as JSON. Stale entries are kept 7 days past expiry.

- [ ] Tests: `test_fresh_then_stale` (ttl=0 → `(v, False)`), `test_survives_reopen`, `test_spend_by_day` (monkeypatch clock), `test_health_roundtrip`. Implement, pass, commit `feat: sqlite store`.

### Task 5: HTTP layer

**Files:** Create `src/demandscout/http.py`, `tests/unit/test_http.py`.

**Interfaces (Produces):** `class Http(user_agent: str, min_interval: float = 0.5)`; `async get(url, *, params=None, headers=None, check_robots=False, timeout=6.0) -> httpx.Response`; `async post(url, *, json=None, data=None, headers=None, auth=None, timeout=6.0) -> httpx.Response`; `async aclose()`. Exceptions: `class Blocked(Exception)` (robots disallow), `class RateLimited(Exception)` (429 after retries). One shared `httpx.AsyncClient(http2=True, follow_redirects=True)`. Per-host pacing: at least `min_interval` between request starts to the same host. Retries: up to 2 on 429/502/503/504, sleeping `Retry-After` (seconds) or 1 s, 2 s; if `Retry-After` > 5 s raise `RateLimited` immediately. Robots: fetch `/robots.txt` once per host (cache in memory), evaluate with `urllib.robotparser` for our UA token `DemandScout`; unreachable robots → allowed.

- [ ] Tests (respx): `test_sends_user_agent`, `test_retries_429_then_ok`, `test_long_retry_after_raises_rate_limited`, `test_no_retry_on_404` (raises `httpx.HTTPStatusError` after 1 call), `test_robots_disallow_raises_blocked`, `test_robots_wildcard_allows`. Implement, pass, commit `feat: polite http client`.

### Task 6: Source interface and parallel runner

**Files:** Create `src/demandscout/registry.py`, `src/demandscout/sources/__init__.py` (empty `SOURCE_CLASSES: list[type[Source]] = []`), `tests/unit/test_runner.py`.

**Interfaces (Produces):**
```python
@dataclass
class Context:
    settings: Settings; http: Http; store: Store

class NeedsSetup(Exception): ...   # message says what to configure

class Source:
    name: ClassVar[str]; title: ClassVar[str]; homepage: ClassVar[str]
    capabilities: ClassVar[frozenset[Capability]]
    via: ClassVar[str] = "api"; ttl: ClassVar[int] = 1800
    setup_hint: ClassVar[str | None] = None
    def __init__(self, ctx: Context)
    def configured(self) -> bool                     # default True
    async def trending(self, topic: str | None, window: Window, limit: int) -> list[Item]
    async def search(self, query: str, limit: int) -> list[Item]
    async def pain(self, topic: str, limit: int) -> list[Item]          # default: search(topic)
    async def competitors(self, idea: str, limit: int) -> list[Item]    # default: search(idea)
    async def communities(self, idea: str, limit: int) -> list[Item]    # default: []
    async def health(self) -> int  # default: len(await trending(None,"week",3)) or search("ai",3)

def all_sources(ctx: Context, names: Sequence[str] | None = None) -> list[Source]
async def run(ctx: Context, sources: list[Source], op: str, *, limit: int, **kwargs) -> RunResult
```
`run` behaviour: skip sources lacking the op's capability (no status); unconfigured → `needs_setup` with `setup_hint`; cache key `f"{name}:{op}:{sorted kwargs}:{limit}"`; fresh hit → `ok`; otherwise call with `asyncio.wait_for(…, settings.source_timeout)` inside an overall `asyncio.wait(…, timeout=settings.budget)`; on success cache with `ttl`; on `NeedsSetup` → `needs_setup`; `Blocked` → `blocked`; `RateLimited` → `rate_limited`; timeout → `timeout`; other exception → `error` (message = `type: msg`, ≤160 chars); in every failure case, a stale cache value is returned with status `stale`. Items are interleaved round-robin by source in each source's own order. `ms` filled.

- [ ] Tests with fake sources: `test_parallel_not_sequential` (three sources sleeping 0.3 s finish in < 0.6 s), `test_slow_source_times_out_others_return` (timeout 0.2), `test_error_isolated`, `test_needs_setup_status`, `test_cache_hit_skips_call`, `test_stale_used_on_failure`, `test_capability_filter`, `test_interleave_order`, `test_all_sources_down_returns_statuses` (Review Focus 1). Implement, pass, commit `feat: source interface and parallel runner`.

### Task 7: Pain-point phrases

**Files:** Create `src/demandscout/pain.py`, `tests/unit/test_pain.py`.

**Interfaces (Produces):** `PhraseType = Literal["wish","looking_for","would_pay","alternative_to","complaint","low_review"]`; `PATTERNS: dict[PhraseType, list[str]]` (regex, case-insensitive), at minimum: wish: `i wish (there was|there were|someone would)`, `why (isn't|is there no) there`; looking_for: `is there (an?|any) (app|tool|service|way)`, `looking for (an?|a good) (app|tool)`, `any recommendations? for`; would_pay: `i('d| would) (happily )?pay`, `take my money`, `shut up and take`; alternative_to: `alternative(s)? to`, `replacement for`; complaint: `(so|really) frustrat`, `hate (that|how|when)`, `doesn't work`, `too expensive`, `(annoying|painful) (to|that)`. `classify(text: str, rating: float | None = None) -> PhraseType | None` (`rating` ≤ 2 → `low_review` if no other match). `queries_for(topic: str) -> list[str]` returns 4 queries: `f'"I wish there was" {topic}'`, `f'"is there an app" {topic}'`, `f'"alternative to" {topic}'`, `f'{topic} "would pay"'`.

- [ ] Tests: one positive and one negative per type; `test_low_review_by_rating`; `test_queries_for_clips_topic` (topic of 500 chars clipped to 200). Implement, pass, commit `feat: pain-point phrase classifier`.

### Task 8: Tools, MCP server, CLI

**Files:** Create `src/demandscout/tools.py`, `src/demandscout/server.py`, `src/demandscout/cli.py`, `tests/unit/test_tools.py`, `tests/unit/test_server.py`, `tests/unit/test_cli.py`.

**Interfaces (Produces):**
```python
DEFAULT_TRENDING = ["hackernews","github","producthunt","huggingface","devto","appstore","lobsters"]
async def trending(ctx, sources=None, topic=None, window="week", max_items=20) -> RunResult
async def search(ctx, query, sources=None, max_items=20) -> RunResult
async def pain_points(ctx, topic, sources=None, max_items=30) -> RunResult   # tags each item with its PhraseType in item.tags[0]; drops unclassified
async def competitors(ctx, idea, max_items=20) -> RunResult
async def validate_idea(ctx, idea, audience=None, region=None, max_items=15) -> RunResult
    # sections: "Demand" (search), "Pain points", "Competitors", "Complaints about competitors"
    # (appstore reviews of top 3 app competitors, rating<=2), "Launches" (producthunt + HN Show HN);
    # notes: signal counts per section + "Score with the validate-idea rubric."
async def find_users(ctx, idea, audience=None, max_items=20) -> RunResult
    # sections: "Communities" (communities op), "Active discussions" (search), "Launch directories" (static list, labelled reference)
async def sources_status(ctx, check=False) -> RunResult  # one SourceStatus per source; check=True runs health()
def clean(text: str, field: str) -> str   # strip; raise ValueError(f"{field} must not be empty"); clip to 200
```
`server.build_server(ctx) -> MCPServer` registers the 7 tools (names in Global Constraints) each with params `(…, max_items: int = 20, format: Literal["compact","json"]="compact") -> str` returning `render(...)`, tool annotations `readOnlyHint=True, openWorldHint=True`, short descriptions (≤ 2 sentences each). Prompts: one per folder in `skills/`, name = folder name, description = SKILL.md front-matter `description`, takes one optional argument (`idea`/`topic`/`niche`) and returns the SKILL.md body with the argument appended. `serve_stdio()`; `serve_http(host="127.0.0.1", port=8765)` wraps `streamable_http_app()` in a Starlette middleware requiring `Authorization: Bearer <http_token>` (401 otherwise) and runs uvicorn; exits with code 2 and a message if `http_token` is unset.

CLI: `demandscout` (no args) = stdio server; `demandscout serve --http [--host --port]`; `demandscout trending|search|pain-points|validate|competitors|find-users <text> [--sources a,b] [--max N] [--json]`; `demandscout sources`; `demandscout doctor` (runs health on all, records to store, exits 1 if any `error`).

- [ ] Tests: tools against fake sources (`test_pain_points_drops_unclassified`, `test_validate_idea_sections`, `test_empty_query_rejected`, `test_long_idea_clipped`); server via in-process `mcp.Client(build_server(ctx))`: `test_exactly_seven_tools`, `test_prompts_match_skills`, `test_call_search_returns_text`; HTTP: `test_http_requires_token` (Starlette TestClient → 401 without header); CLI: `test_cli_search_json` (monkeypatched registry). Implement, pass, commit `feat: tools, MCP server and CLI`.

### Tasks 9–11: Sources (parallel batches)

Each source module: one class, `name` lowercase, capabilities, `via`, `ttl`, using `ctx.http`; parse into `Item`s; `engagement` keys from {`points`,`comments`,`stars`,`downloads`,`likes`,`reviews`,`rating`,`installs`,`votes`}; price in `extra["price"]` (string as shown). Each gets `tests/sources/test_<name>.py` using respx with a recorded fixture in `tests/fixtures/<name>/` (record once with a live call; trim to ≤ 5 items) asserting: ≥1 item, title/url non-empty, `source == name`; plus `test_<name>_bad_payload` (HTML or `{}` → empty list or `ValueError`, never a crash in `run`). Plus one `@pytest.mark.live` smoke test per source in `tests/sources/test_live.py` (parametrized over all sources: `health()` returns ≥ 1 or raises `NeedsSetup`). The old fetchers in `src/mcp_server_trending/fetchers/<name>/fetcher.py` are reference for URLs and parsing.

**Task 9 — open sources, new or reworked:** `hackernews` (TRENDING via Firebase topstories/beststories; SEARCH, PAIN via Algolia `search` with `tags=story` and `tags=comment`; COMMUNITY: none), `appstore` (SEARCH, COMPETITORS via iTunes Search `entity=software&country=<region>`; TRENDING via `rss.marketingtools.apple.com/api/v2/<region>/apps/top-free/<n>/apps.json`; extra method `reviews(app_id, limit) -> list[Item]` from `itunes.apple.com/<region>/rss/customerreviews/id=<id>/sortby=mostrecent/json` with `engagement["rating"]`), `bluesky` (needs BLUESKY_HANDLE + BLUESKY_APP_PASSWORD; session via `bsky.social/xrpc/com.atproto.server.createSession`; SEARCH, PAIN via `app.bsky.feed.searchPosts?sort=top`), `mastodon` (TRENDING via `/api/v1/trends/statuses`; SEARCH, COMMUNITY via `/api/v1/timelines/tag/<tag>` with tag = query words joined, alphanumeric), `huggingface` (TRENDING: models, spaces `sort=trendingScore`, daily papers; SEARCH via `/api/models?search=` and `/api/spaces?search=`), `github` (TRENDING: `github.com/trending?since=<daily|weekly|monthly>` page, `via="page"`, robots checked; SEARCH/COMPETITORS: `api.github.com/search/repositories`; PAIN: `search/issues?q=<topic> "feature request" is:issue&sort=reactions`; optional GITHUB_TOKEN), `stackexchange` (SEARCH/PAIN via `api.stackexchange.com/2.3/search/advanced?site=stackoverflow&order=desc&sort=votes`), `producthunt` (TRENDING via RSS `https://www.producthunt.com/feed`, `via="feed"`; SEARCH/COMPETITORS filter feed by query terms).

**Task 10 — ported open sources:** `devto`, `hashnode` (GraphQL `https://gql.hashnode.com` feed query), `medium` (RSS `medium.com/feed/tag/<tag>`, default tag `startup`), `npm` (search requires text; TRENDING needs topic, default `mcp`), `pypi`, `vscode`, `wordpress`, `remoteok`, `weworkremotely` (RSS), `arxiv`, `semanticscholar` (optional key), `lobsters`, `echojs`, `betalist`, `alternativeto` (COMPETITORS), `replicate`, `juejin`, `v2ex`. Drop: CodePen, Chrome curated, Medium curated, OpenReview, Papers with Code, There's An AI For That, Gumroad (no allowed endpoint found — revisit), TrustMRR (needs a browser; revisit), Twitter/Nitter, Indie Hackers Firebase, ModelScope (out of audience).

**Task 11 — keyed and search-route sources:** `websearch.py`: `async def web_search(ctx, query, limit, include_domain: str | None) -> list[Item]` dispatching to Brave (`GET api.search.brave.com/res/v1/web/search`, header `X-Subscription-Token`), Tavily (`POST api.tavily.com/search`, `Authorization: Bearer`), Exa (`POST api.exa.ai/search`, header `x-api-key`), SearXNG (`GET <url>/search?format=json`), raising `NeedsSetup` when none configured. Search-route sources (`via="search"`, SEARCH+PAIN, never fetch the target site): `indiehackers` (domain indiehackers.com), `x_web` (x.com), `reddit_web` (reddit.com; also COMMUNITY: extract `r/<name>` from URLs), `googleplay` (play.google.com, COMPETITORS), `chromestore` (chromewebstore.google.com, COMPETITORS). `x.py`: `x` source (X_BEARER_TOKEN; SEARCH/PAIN via `GET api.x.com/2/tweets/search/recent` with `max_results` = clamp(limit,10,100), `tweet.fields=created_at,public_metrics,author_id`; before each call check `spent_today("x") + max_results*0.005 <= x_daily_budget_usd` else `NeedsSetup("X daily budget reached")`; after, `add_spend("x", len(data)*0.005)`). `reddit.py`: `reddit` source (REDDIT_CLIENT_ID/SECRET; client-credentials token; SEARCH/PAIN `oauth.reddit.com/search`; COMMUNITY `oauth.reddit.com/subreddits/search`). Tests: `test_x_budget_blocks_call` (Review Focus 5), `test_websearch_needs_setup_without_provider`, per-provider respx fixtures, `test_reddit_web_extracts_subreddits`.

Commit per task: `feat: open sources`, `feat: ported sources`, `feat: keyed and search-route sources`.

### Task 12: Skills, docs, packaging extras

**Files:** Create `skills/*/SKILL.md` (4), `AGENTS.md`, `README.md` (rewrite), `Dockerfile`, `docker-compose.searxng.yml`, `searxng/settings.yml` (json format enabled, limiter off for localhost), `.env.example`, `.github/workflows/ci.yml` (ruff + pytest on 3.11–3.13), `.github/workflows/doctor.yml` (weekly `demandscout doctor`, opens/updates an issue on failure via `gh`).

SKILL.md front-matter: `name`, `description` (when to use). Bodies follow the design §7; `validate-idea` contains the rubric: Demand 0–3, Willingness to pay 0–3, Competition gap 0–2, Build effort for a solo dev 0–2 → total /10, each score must cite evidence links; verdict go ≥7, pivot 4–6, drop ≤3. `find-an-idea` asks at most 3 questions then runs tools. `first-100-users` respects each community's self-promotion rules and drafts posts. README: what it is, 30-second install for Claude Code (`claude mcp add demandscout -- uvx demandscout`), Claude Desktop, Cursor, Codex, Gemini CLI, VS Code, ChatGPT (HTTP + token); "what each key unlocks" table; access policy section; credits to Talljack.

- [ ] Test: `test_prompts_match_skills` from Task 8 passes with real skills; `uv build` produces a wheel containing `demandscout/skills/validate-idea/SKILL.md` (check with `unzip -l`). Commit `docs: skills, README, deployment files`.

### Task 13: Remove the old package

- [ ] Delete `src/mcp_server_trending/`, old `tests/*.py` at tests root, `test_new_platforms.py`, `CI_FIX.md`, `NEW_PLATFORMS_SUMMARY.md`, `PACKAGE_REFACTOR.md`, `PRD.md`, `SMITHERY_*.md`, `TEST_REPORT.md`, `deploy.sh`, `install.sh`, `smithery.yaml`, `docs/*.md` (old), `examples/`, `uv.lock` (regenerate). `uv run ruff check . && uv run pytest` → all pass. Commit `chore: remove legacy package`.

### Task 14: End-to-end tests

**Files:** Create `tests/e2e/test_stdio_e2e.py`, `tests/e2e/test_cli_e2e.py`, `tests/e2e/test_searxng_e2e.py`.

- [ ] `test_stdio_lists_seven_tools_and_prompts` (not live): launch `uv run demandscout` via `StdioServerParameters`, `list_tools` names == the 7, `list_prompts` == 4 skills.
- [ ] `@live test_stdio_each_tool_answers`: call every tool with realistic input (`trending{}`, `search{"query":"habit tracker"}`, `pain_points{"topic":"invoicing"}`, `competitors{"idea":"habit tracker"}`, `validate_idea{"idea":"rent receipts for small landlords"}`, `find_users{"idea":"tip pool calculator"}`, `sources{}`), assert non-error result, text contains `Sources:`, and each of `trending/search/competitors` has ≥ 5 items; whole call < 12 s.
- [ ] `@live test_cli_doctor_runs`: `demandscout doctor --json` exits 0 or 1, prints one status per source.
- [ ] `@live test_searxng_search_route` (skipped unless `SEARXNG_URL` set): `search{"query":"habit tracker","sources":["indiehackers","reddit_web"]}` returns ≥ 1 item with `via == "search"`.
- [ ] Run: `docker compose -f docker-compose.searxng.yml up -d`, `SEARXNG_URL=http://localhost:8888 uv run pytest -m live -v` → all pass (record which sources are `needs_setup`). Commit `test: end-to-end suite`.

### Task 15: Verify with the owner's Claude

- [ ] Claude Code: `claude mcp add --scope user demandscout -- uv --directory /Users/toni798/demandscout run demandscout`; `claude mcp list` shows `demandscout ✓ Connected`.
- [ ] Headless runs: `claude -p "Use the demandscout tools: validate the idea 'rent receipts for small Ontario landlords' and give a go/pivot/drop verdict with evidence links." --allowedTools "mcp__demandscout__*"` → answer cites demandscout results with links. Repeat for `find_users` and the `validate-idea` prompt.
- [ ] Claude Desktop: add `demandscout` to `claude_desktop_config.json` (keep existing servers), restart the app, and confirm with computer use that the tools appear and a chat call succeeds.
- [ ] Record results in `docs/VERIFICATION.md`. Commit.

### Task 16: Publish on GitHub

- [ ] Push branch, open PR "DemandScout v0.2" with summary and verification results, merge to `main`, `gh repo edit --description "…" --add-topic mcp,indie-hackers,market-research,trends,mcp-server`. Tag `v0.2.0`. (PyPI publish is left to the owner: needs their PyPI account; README documents `uvx --from git+https://github.com/Anthonysu798/demandscout demandscout` until then.)
