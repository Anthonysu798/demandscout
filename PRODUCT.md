# DemandScout: product truth

> Written without an interview, because the owner asked for autonomous work with no questions. Facts come from the README, the code and real runs. Lines marked *(assumption)* are inferences to confirm.

## What it is

DemandScout is an open-source (MIT) MCP server and CLI. It gives an AI agent (Claude, Codex, Cursor, Gemini and others) live market research for deciding what to build and who to sell it to. It searches up to 31 public sources in parallel. 23 of them work with no setup: Hacker News, GitHub, X via x.md, Product Hunt, the App Store, Stack Overflow, Reddit's archive, Mastodon, npm and more. It returns linked, dated evidence: pain points tagged #wish, #looking_for, #would_pay, #alternative_to, #complaint and #low_review, plus competitors with prices and ratings, complaints about them, launches, and the communities where the first users are.

## Who it's for

Indie developers and solo founders who build with AI coding agents and want to know whether an idea is worth months of work before they start. *(assumption)* They're technical, skeptical of hype, and live in terminals, GitHub, Hacker News and Reddit.

## The job

"Before I build this, show me real people asking for it, and who I'd be competing with." The product replaces an AI's guess with quotes people actually posted, each with a link and a date.

## Proof we can show

- Real output: `validate "a tool that turns flaky CI test failures into GitHub issues"` returned 20 pain points, 14 competitors and 7 complaints in about 7 seconds (December 2026).
- 8 tools, 4 agent skills, 434 tests, MIT, no telemetry, runs locally, no account.
- Access policy: official APIs first, robots.txt respected, an honest User-Agent, and no fake browsers, proxies or CAPTCHA solving.

## What we must not claim

Stars, users, testimonials, speedups or rankings we don't have. The project is new; its credibility comes from showing real output and being honest about what's set up.

## Primary action

Install it. That means running one command (`claude mcp add …` or the uvx command), or copying the "install me" prompt into an AI agent. Secondary: star or read the code on GitHub.

## Voice

Plain, specific and a little dry. It shows evidence instead of adjectives, and it's honest about limits ("23 of 31 work with no setup").
