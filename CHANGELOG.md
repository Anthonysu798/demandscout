# Changelog

## Unreleased

Open-source launch kit. No code changes.

- New README: logo, a demo rendered from a real `validate` run, a one-click VS Code install, setup for every major client, a prompt that has your agent install DemandScout, seven copy-paste workflow prompts, and logo walls for sources and clients.
- `assets/`: logo (light and dark), icon, social preview and 37 source and client logo tiles built from Simple Icons (CC0).
- `llms.txt` for AI crawlers and agents.
- `SECURITY.md`, `CODE_OF_CONDUCT.md`, issue templates (bug, new source, feature) and a pull request template.
- Landing page in `site/`, built with Vite, React, Tailwind, Radix and GSAP (`npm ci && npm run build` in `site/`). A white field-sheet design: an editable hero question above a live product window that replays a recorded `validate_idea` run, a source strip that moves with the scroll, a sentence that fills with ink as you read it, a pinned survey station where every source answers along its own sight line at its real recorded time, an evidence section whose map camera follows the post you are reading, a bento of the eight tools with real mini interfaces, install tabs for seven clients and copy-paste prompts that carry your idea, and a closing panel that opens to full width. Three recorded runs; `scripts/record_site_runs.py` regenerates them. A GitHub Pages workflow builds and deploys it once Pages is turned on.
- Launch film (`site/public/media/launch.mp4`, 38 s, white to match the site) and a page walkthrough (`site/public/media/walkthrough.mp4`), both captured from the real page and data.
- Search and AI visibility: the landing page is rendered to HTML at build time so crawlers and AI engines read it without JavaScript; canonical URL, Open Graph and Twitter tags; JSON-LD for the app, source code, FAQ and film; `robots.txt`, `sitemap.xml`, `llms.txt` and `llms-full.txt` on the site; 15 questions answered on the site and in the README FAQ.
- New identity: Bricolage Grotesque wordmark with a benchmark mark in signal orange, a white field-sheet social preview, fonts under the SIL Open Font License.

## 0.3.2 — 2026-12-18

`pain_points` (and the Pain points section of `validate_idea`) finds many more results.

| Topic | 0.3.1 | 0.3.2 |
|---|---|---|
| a tool that turns flaky CI test failures into GitHub issues | 1 | 20 |
| invoicing for freelance designers | 0 | 8 |
| habit tracker for people with ADHD | 1 | 8 |
| rent receipts for small landlords | 1 | 2 |
| meal planning for diabetics | 0 | 2 |

### Changed
- **More ways people ask and complain are recognised:** how-to questions ("How can I retry a failed test?", "how do you detect flaky tests?"), "best way to", "need advice", "any tips", "good … for …?", "asking for help", feature requests ("[Feature] …", "Please support …", "It would be great if …"), and complaints such as "making me crazy", "sooo hard to fix", "I'm struggling with", "sick of". These broad phrasings are checked last, after the specific ones ("I'd pay", "alternative to", "doesn't work") and a 1–2 star rating, so they never hide a stronger signal. Explainers, launches, support-page boilerplate and job threads stay untagged.
- **20 candidates per source** before the pain-phrase filter, up from about 5; the filter drops most of them. Requests cost the same. The X API, which charges per post read, keeps its normal share.
- **Reddit gets a second search** with "recommendations" added, which finds people asking for options; the plain search mostly finds discussions. The two lists are interleaved, and the second search is optional: it gets half the source's time, and if either search fails the other's results are kept. Other web-search routes still make one search.
- **Word forms match:** "diabetics" matches "diabetes", "planning" matches "plans", "invoicing" matches "invoice" (the same root once a common ending such as -s, -es, -ing, -ics or -ation is removed; "hard" still doesn't match "hardware"). This applies to every tool's relevance filter.
- **Excerpts centre on the phrase that decided the tag.**
- **Most relevant first:** pain points are ranked by keywords in the title, then in the text, so a feature request that only mentions the topic in passing ranks below one about it.

`validate_idea` takes the same time (7 s for the ADHD habit tracker) and its Pain points section went from 1 to 8 signals.

## 0.3.1 — 2026-12-18

Better results for ideas written as a whole sentence, found by validating "a tool that turns flaky CI test failures into GitHub issues automatically" with GitHub and Stack Exchange keys set.

### Fixed
- **GitHub competitors were empty for sentence-length ideas.** Repository search needs every word to match, so DemandScout now sends 4 keywords and retries with 2 when 4 find nothing. Queries that are already GitHub syntax (a qualifier such as `language:go`, or a quoted phrase) go as written. For the example idea, competitors went from 3 to 15 signals, including real flaky-test tools.
- **GitHub feature-request issues were off topic.** Issue search now matches the title and body only (`in:title,body`), so popular issues that just mention a word in their comments no longer come first.
- **npm answered `400 Bad Request` to long ideas.** The registry rejects search text over 64 characters; DemandScout now sends up to 4 whole keywords within that limit, and the query as typed when its keywords come to one letter (`C#`, `c++`).
- **Product Hunt matched any shared word.** "turns" pulled in every "Turn X into Y" launch. It now uses keywords and ranks entries by how many they match.
- **Generic product words aren't keywords any more:** tool, tools, turns, turning, automatically, helps, lets, allows. ("turn" stays, for turn-based games.) They had pushed the real topic out of the keyword list.
- Live tests skip a source whose API times out upstream, as they already did for rate limits; the tools still report it as `timeout`.

## 0.3.0 — 2026-12-18

X and Reddit get keyless routes, following two references: [x.md](https://mdfromx.com) for X and [reddit-mcp-server](https://github.com/jordanburke/reddit-mcp-server) for Reddit.

### New
- **`read` tool** (8th tool; CLI `demandscout read <url>`) reads one post in full with its replies or comments, so the AI can quote real people. It works on X posts (through x.md), Reddit posts (through the official API if you have keys, otherwise the Arctic Shift archive) and Hacker News items. Other links get a note naming the supported sites.
- **`x_md` source:** X search and pain points through x.md's free public API, with no key or login. It allows 5 searches a minute, so it makes one query per request. If x.md is down, it shows `rate_limited` and `x_web` still covers X. Optional `X_MD_URL` (self-hosted copy) and `X_MD_API_KEY`.
- **`reddit_archive` source:** subreddits named for the idea (public, not NSFW, on topic, ranked by members), their rules, and threads, from the Arctic Shift archive with no key.
- **`find_users` gains "Posting rules":** the self-promotion, advertising, spam and survey rules of the top 3 subreddits it finds, so launch posts don't get removed.

### Changed
- The Reddit official source states Reddit's timeline: no new API access since 2026-10-31, and the public API closes in March 2027.
- Results show the author. A reply prints its text once instead of twice, at up to 600 characters.
- Mastodon hashtags skip generic words (no more `#people`). `find_users` lists each community once.

## 0.2.1 — 2026-12-18

Found by running the tools against real ideas, from Claude and from the CLI.

### Better results
- **Pain points** come back for most ideas. The detector now recognises how people actually ask online ("what apps are you using…", "recommendations?", "how do I create a … spreadsheet", "need help making…", "…doesn't give me receipts"). Search-engine sources run one plain query instead of five. Previews centre on the matching sentence. Hacker News comments are limited to the last 3 years.
- **Complaints about competitors** come from threads that name the top competitors ("<name> alternative"), because Apple's review RSS no longer returns reviews. A thread must also be about the idea, so a product called "Momo" doesn't pull in unrelated posts.
- **Relevance**: generic words (people, small, best, free…) don't count as topic matches. Ideas with 3 or more keywords need 2 matching keywords per result.
- **X via web search** keeps only x.com and twitter.com posts and profiles, not developer or transparency pages. Pain results from it must be posts.

### Speed and limits
- The search engine route shares identical searches (between tools, and for 10 minutes) and sends at most 3 requests at a time. The bundled SearXNG drops DuckDuckGo, which answers automated queries with a CAPTCHA, and answers within 2.5 s.
- Hacker News trending is one request (it was one request per story, which timed out for large requests).
- `validate_idea` fetches competitor complaints as soon as competitors answer and stops about 1 s after the budget (it could take 14 s).
- Stack Overflow, GitHub without a token, and search engines get only the plain topic, not the phrase variants, which saves their small quotas. A used-up Stack Exchange quota shows as `rate_limited`. The optional new `STACKEXCHANGE_KEY` raises its limit from 300 to 10,000 requests a day.

### Correctness
- `max_items` is limited to 1–100 in every tool (it was negative-sliceable).
- `trending` takes `region`. The `sources` tool takes `max_items`. `find_users` clips the combined idea and audience to 200 characters.
- Naming a source that can't do the request (for example `search` with `juejin`) adds a note instead of silently returning nothing.
- robots.txt follows RFC 9309: a 4xx response means no rules; a 5xx response or an unreachable file blocks the site, and it is checked again after 10 minutes.

## 0.2.0 — 2026-12-18

First release as DemandScout: 7 tools, 29 sources, 4 skills. See [docs/VERIFICATION.md](docs/VERIFICATION.md).
