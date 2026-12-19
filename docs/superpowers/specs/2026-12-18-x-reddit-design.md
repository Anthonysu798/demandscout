# X and Reddit, built on two references — design

Date: 2026-12-18. References chosen by the owner: [x.md](https://mdfromx.com/mcp) for X, and [jordanburke/reddit-mcp-server](https://github.com/jordanburke/reddit-mcp-server) for Reddit.

## Why

DemandScout is one MCP server for "what to build and who to sell it to". Today X and Reddit come in only through the search engine route (`x_web`, `reddit_web`), plus official APIs that need keys most people can't get. The two references show keyless routes that read posts, replies, subreddits and their rules. Those are exactly what an indie developer needs for evidence and for finding first users.

## What the references showed (checked live on 2026-12-18)

- **x.md** is a free public service, with no key and no login. It serves public X posts, threads, replies, profiles and search as JSON. It says its data comes from public upstream endpoints and FxTwitter. Its robots.txt allows `/api` for all agents (`ai-input=yes`). Limits: 600 API calls a minute and 5 uncached searches a minute per IP. Its terms forbid bulk or firehose collection. An optional bearer key is handed out by its maintainer.
  - Live state: reading a post and a sample of its direct replies works. Search and profile lookups were failing upstream (503 `search_unavailable`, and a profile returned 404); the site shows a disruption banner.
- **Reddit** stopped accepting new API access on 2026-10-31 and ended RSS on 2026-11-13. It closes public API access in March 2027. The reference falls back to **Arctic Shift**, a free volunteer archive of Reddit; its robots.txt allows all.
  - Live state: subreddit search by name prefix, subreddit rules and posts by id work. Keyword search needs a named subreddit and was answering "Timeout. Maybe slow down a bit" all day.

## Design

1. **New source `x_md`** (`sources/xmd.py`) covers search and pain. It calls `GET {X_MD_URL}/api/v1/search?feed=top&format=json&full=true`.
   - Settings: `X_MD_URL` (default `https://mdfromx.com`, self-hostable) and an optional `X_MD_API_KEY` sent as a bearer token.
   - `phrase_queries = False` because of the 5-searches-a-minute limit.
   - A 503 or 429 becomes `rate_limited` with x.md's own explanation and a pointer to `x_web`. `x_web` stays as the fallback.
2. **New source `reddit_archive`** (`sources/arcticshift.py`) covers communities. It looks up subreddits by name prefix for the idea's keywords, skipping NSFW and non-public ones, and ranks them by subscribers. It also offers rules, a post and a comment tree as helpers. It does not search keywords, because the archive can't search all of Reddit and its subreddit search is overloaded.
3. **New tool `read(url, max_items)`.** It reads one post with its replies or comments, so the AI can quote real threads:
   - **X status links** go through x.md: the post, then a sample of its direct replies.
   - **Reddit post links** use the official API when keys are set, otherwise Arctic Shift.
   - **Hacker News item links** use the Algolia items API.
   - **Any other link** returns a note naming the supported sites.
   - The post's full text is shown, not clipped.
4. **`find_users` gains "Posting rules".** For the top 3 subreddits it finds, it shows the rules about self-promotion, advertising, links or surveys, from Arctic Shift. This step is time-bounded. It is the "read the rules before posting" advice, done for the user.
5. **Reddit official source:** the setup hint states Reddit's 2026 closure timeline.
6. The CLI gets `demandscout read <url>`. The skills, AGENTS.md and README mention `read` and posting rules.

## Policy

Both services publish an API for programs and allow it in robots.txt. All calls go through `ctx.http`, which sends the honest User-Agent, paces requests per host and honours `Retry-After`. Results are cached (x.md for 30 min; the archive for 6 h, or 24 h for rules). There are no logins, cookies, fake browsers or bulk collection. DemandScout never touches X or Reddit pages directly through these routes.

## Not doing

- Write tools from the Reddit reference (posting, replying, deleting). DemandScout only reads.
- Follower and following lists, and bulk profile import from x.md. They aren't needed for the questions DemandScout answers, and x.md asks callers not to bulk-collect.

## Tests

- Recorded fixtures for every new call; status mapping for 503, 404 and timeouts.
- `read` routing for each supported site and for unknown links.
- `find_users` rules section: rules are filtered, and the step stays within its time bound.
- Live tests for `x_md` and `reddit_archive`. A live failure from an upstream outage reports `rate_limited` and skips the test; it doesn't fail it.
- Stdio e2e tests call the new `read` tool.
