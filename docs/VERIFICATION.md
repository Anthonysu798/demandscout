# Verification — v0.3.2

Run on 2026-12-18, macOS, Python 3.12, local SearXNG on `http://localhost:8888`. Newest results first.

## 0.3.2

| Check | Result |
|---|---|
| `uv run pytest` | 434 passed |
| `uv run ruff check .` | clean |
| `pytest -m live` with keys | 39 passed, 5 skipped (Bluesky, Reddit API and X API need keys; x.md search and Semantic Scholar were down or rate-limiting) |
| `pain_points`, 5 topics, 0.3.1 → 0.3.2 | flaky CI 1 → 20, freelance invoicing 0 → 8, ADHD habit tracker 1 → 8, rent receipts 1 → 2, diabetic meal planning 0 → 2 |
| Independent code review | 6 findings; 5 fixed test-first (broad patterns hid would_pay, complaints and low ratings; root matching let hard match hardware; boilerplate false positives; Reddit second search could lose or cut results; excerpts centred on the wrong phrase). Not changed: wish-tagged 5-star reviews count as complaints about competitors (feature requests belong there), and ranking by relevance can let one source fill the top |
| `validate_idea` time, ADHD habit tracker | 7 s before and after; Pain points 1 → 8 |

## 0.3.1

With a GitHub token and a Stack Exchange key set (both free).

| Check | Result |
|---|---|
| `uv run pytest` | 361 passed |
| `uv run ruff check .` | clean |
| `pytest -m live` (sources plus stdio e2e) | 38 passed, 6 skipped (Bluesky, Reddit API and X API need keys; x.md search, arXiv and Semantic Scholar were down or rate-limiting upstream). The Stack Exchange test, skipped in 0.3.0, now runs with the key |
| Independent code review | 7 findings; 4 fixed test-first (npm one-letter and mid-word text, GitHub qualifiers and quotes, "turn" kept as a keyword) plus a doc heading. Not changed: the GitHub retry can add up to 2 searches per `validate_idea`, only when 4 keywords find nothing; the audience isn't part of GitHub and npm queries, which match every word |
| Keys | GitHub: 5,000 requests an hour, 30 searches a minute. Stack Exchange: 10,000 requests a day |

`validate_idea` for "a tool that turns flaky CI test failures into GitHub issues automatically", before and after:

| Section | 0.3.0 | 0.3.1 |
|---|---|---|
| Demand | 17 | 20 |
| Pain points | 0 | 1 |
| Competitors | 3 (one unrelated MIDI tool) | 15 (flaky-test tools from GitHub and npm, among others) |
| Complaints about competitors | 0 | 7 |
| npm | error (400) | ok |

## 0.3.0

Without API keys.

| Check | Result |
|---|---|
| `uv run pytest` | 348 passed |
| `uv run ruff check .` | clean |
| `pytest -m live` (sources plus stdio e2e, including 3 `read` calls) | 38 passed, 6 skipped, on 3 runs in a row (Bluesky, Reddit API and X API need keys; x.md search was down upstream; Stack Exchange's keyless quota was used up; Semantic Scholar rate-limits keyless clients). One earlier run had a single failure that didn't recur, most likely a slow search-engine response. |
| `demandscout doctor` | exit 0; 31 sources, 28 ready |
| MCP client on Claude Desktop's registered command | 8 tools; `read`, `find_users` and `validate_idea` answered |
| Independent code review of the branch | 9 findings; 8 fixed test-first. Not fixed: share links (`reddit.com/r/x/s/…`) need a redirect from reddit.com, so `read` gets the "supported sites" note for them |

Live `read` runs:

| Link | Result |
|---|---|
| An X Article post by @trq212 | full article text plus replies, through x.md, 3 s |
| r/OntarioLandlord "Rental Receipts" | post plus 4 comments, from the Arctic Shift archive, 3–4 s |
| A Hacker News "Ask HN" item | story plus 4 comments, from Algolia, 1 s |
| example.com | a note listing the supported sites |

Live `find_users` "Posting rules": for the ADHD habit tracker, it listed r/ADHD's "No Advertising/Self-Promotion" and "AMAs and Research Recruitment Require Approval", and r/AuDHDWomen's "No posts looking for study participation". For the tip pool calculator, the communities were r/restaurant, r/excel and r/sheets.

The x.md post and replies endpoints worked all day. Its search and profile lookups returned 503 or 404 upstream, and its site showed a disruption banner. The Arctic Shift subreddit, rules, post and comment endpoints worked; its keyword search (not used) answered "Timeout. Maybe slow down a bit".

## 0.2.1

| Check | Result |
|---|---|
| `uv run pytest` | 290 passed |
| `uv run ruff check .` | clean |
| `pytest -m live` | 34 passed, 5 skipped (Bluesky, Reddit API and X API need keys; Stack Exchange's keyless quota was used up by testing; Semantic Scholar rate-limits keyless clients) |
| `demandscout doctor` | exit 0 |
| Claude Code (`claude mcp get demandscout`) | Connected |
| Claude Code session calling `validate_idea` | worked (v0.2.0 server, before these fixes) |
| MCP client on the registered command, every tool | all answered; `max_items: 0` rejected with a validation error; a Chinese query returned Chinese apps; naming a source that can't search returned a note |

Live `validate_idea` runs, each about 5 s:

| Idea | Pain points found |
|---|---|
| tip pool calculator for restaurant staff | "Tip pool calculator its killing my brain" (r/sheets), "Employee Tip Pool Calculator" (r/excel), "How do I create a tip pooling spreadsheet?" (r/excel), "[REQUEST] Need help making tip pool calculation more fair!" |
| habit tracker for people with ADHD | "What is the best app for habit tracking/task managing?" (r/ADHD), "Habit Trackers/helpful apps for AuDHD" |
| rent receipts and a rent ledger for small Ontario landlords | "Landlord Not Providing Tenants Receipts and Ledgers", "My landlord doesn't give me rent receipts" (r/Brooklyn) |

Competitors were on topic for all three ideas, for example Habjour, EasyDo and Ember for ADHD, and Rent Ledger, Stessa and RentRedi for landlords. See [CHANGELOG.md](../CHANGELOG.md) for what changed.

## 0.2.0

## Automated tests

| Suite | Command | Result |
|---|---|---|
| Unit + recorded-fixture source tests | `uv run pytest` | 223 passed |
| Lint | `uv run ruff check .` | clean |
| Live end-to-end (real internet) | `SEARXNG_URL=http://localhost:8888 uv run pytest -m live` | 35 passed, 4 skipped |
| Wheel | `uv build`, install into a clean venv | wheel contains `demandscout/skills/*/SKILL.md`; installed server serves all 4 prompts |

The 4 live skips are expected: Bluesky, Reddit's official API and X's official API need your own keys, and Semantic Scholar answers 429 to keyless clients most of the time. Each reports `needs_setup` or `rate_limited`, not an error. Without keys, `reddit_web` and `x_web` cover Reddit and X through the search route.

The live e2e suite starts the real server over stdio and calls every tool, runs the CLI (`doctor`, `validate`), and checks the SearXNG route.

## Sources (`demandscout doctor`, live)

29 sources: 25 `ok`, 3 `needs_setup` (bluesky, reddit, x), 1 `rate_limited` (semanticscholar). Exit code 0.

## As an MCP client sees it

The exact command registered in Claude Code and Claude Desktop (`uv --directory /Users/toni798/demandscout run demandscout`, `SEARXNG_URL=http://localhost:8888`) was started by an MCP client over stdio:

- 7 tools: `trending`, `search`, `pain_points`, `validate_idea`, `competitors`, `find_users`, `sources`, all marked read-only.
- 4 prompts: `find-an-idea`, `first-100-users`, `validate-idea`, `weekly-brief`.

| Call | Time | Output |
|---|---|---|
| `validate_idea` "rent receipts and a rent ledger for small Ontario landlords", region `ca` | 4.3 s | 17 links |
| `find_users` "tip pool calculator for restaurant staff" | 3.4 s | 22 links; top communities `#restaurant` (Mastodon), r/excel, r/sheets |
| `trending` | 2.6 s | 8 links |
| `sources` | <0.1 s | status of all 29 |

`claude mcp get demandscout` → `Status: ✔ Connected`. Claude Code started the server and completed the MCP handshake.

## Problems the live runs found, now fixed

Each fix has a test that failed first.

1. **Off-topic results.** Trending feeds returned unrelated items, such as a calendar app or a crypto-wallet npm package, for a rent-ledger idea. Fix: results must share at least a third of the idea's keywords (`relevance.py`).
2. **Empty pain points.** Long ideas wrapped in phrase quotes matched nothing. In `validate_idea`, the local search engine was also paced past the time budget. Fixes: phrase searches use the idea's 3 main keywords, the user's own `localhost` search engine is not paced, and new phrases ("what apps do you use…", "can anyone suggest…") were added.
3. **Duplicate store entries.** The same Play Store app appeared once per locale link. Fix: one canonical URL per app ID.
4. **`doctor` failed when a source was rate-limited.** Fix: health checks report `rate_limited` or `blocked`, not `error`.
5. **Noisy logs.** httpx logged every request into the MCP client's log. Fix: silenced below WARNING.

## Not verified yet

- **A full headless chat (`claude -p`).** New sessions hit the account's weekly usage limit (it resets Dec 20, 3 am Toronto time). The tools were called from an open Claude Code session instead. After the reset, run:

  ```bash
  claude -p "Use demandscout to validate 'rent receipts for small Ontario landlords' and score it with the validate-idea rubric, citing links" --allowedTools "mcp__demandscout__*"
  ```

- **Claude Desktop.** `demandscout` is added to `claude_desktop_config.json` (the `trending` and `ida-pro-mcp` entries are kept). Desktop loads MCP servers only at startup, so restart the app once to pick it up.
- **Bluesky, Reddit API and X API live.** They need your keys. Their tests use recorded responses in each API's documented format.

## Known limits

- Search-route results depend on SearXNG's upstream engines. Bursts of queries can make Google or DuckDuckGo pause; the source then shows `rate_limited`. Brave, Tavily or Exa keys are steadier.
- A one-word ambiguity can slip through the relevance filter: "ledger" also matches the Ledger crypto wallet. The AI reading the results drops these easily.
