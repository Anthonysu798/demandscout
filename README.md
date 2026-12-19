<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
  <img alt="DemandScout" src="assets/logo-light.svg" width="460">
</picture>

### Find what to build. Prove people want it. Find your first 100 users.

DemandScout gives your AI agent live market research: real posts, reviews, launches and competitors from up to 31 sources, each one linked and dated. Your AI cites what people actually said instead of guessing.

[![CI](https://github.com/Anthonysu798/demandscout/actions/workflows/ci.yml/badge.svg)](https://github.com/Anthonysu798/demandscout/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/tag/Anthonysu798/demandscout?label=release&color=E8472A)](https://github.com/Anthonysu798/demandscout/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-0A0E0B)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org)
[![MCP server](https://img.shields.io/badge/MCP-server-0A0E0B)](https://modelcontextprotocol.io)

[![Install in VS Code](https://img.shields.io/badge/Install_in_VS_Code-1B5A9C?style=flat)](https://vscode.dev/redirect?url=vscode%3Amcp%2Finstall%3F%257B%2522name%2522%253A%2522demandscout%2522%252C%2522type%2522%253A%2522stdio%2522%252C%2522command%2522%253A%2522uvx%2522%252C%2522args%2522%253A%255B%2522--from%2522%252C%2522git%252Bhttps%253A%252F%252Fgithub.com%252FAnthonysu798%252Fdemandscout%2522%252C%2522demandscout%2522%255D%257D) <sub>([Insiders](https://vscode.dev/redirect?url=vscode-insiders%3Amcp%2Finstall%3F%257B%2522name%2522%253A%2522demandscout%2522%252C%2522type%2522%253A%2522stdio%2522%252C%2522command%2522%253A%2522uvx%2522%252C%2522args%2522%253A%255B%2522--from%2522%252C%2522git%252Bhttps%253A%252F%252Fgithub.com%252FAnthonysu798%252Fdemandscout%2522%252C%2522demandscout%2522%255D%257D))</sub>

[**Live site**](https://anthonysu798.github.io/demandscout/) · [Watch the 38-second film](site/public/media/launch.mp4) · [Quick start](#quick-start) · [Copy-paste prompts](#copy-paste-prompts) · [Tools](#what-your-ai-gets) · [Sources](#31-sources-23-with-zero-setup) · [How it plays fair](#how-it-plays-fair) · [FAQ](#faq)

<br>

<a href="https://anthonysu798.github.io/demandscout/"><img alt="The question “Is a tool that turns flaky CI failures into GitHub issues worth building?” set over contour lines on white paper, with the DemandScout name and repository link" src="assets/social-preview.png" width="860"></a>

<sub>Each red point is a real post from a recorded run (December 2026). The <a href="https://anthonysu798.github.io/demandscout/">landing page</a> (source in <a href="site/">site/</a>) lets you explore three recorded runs.</sub>

</div>

---

## Why DemandScout

Ask a chatbot "is my idea any good?" and it answers from training data that is months old, with no sources. That's how people spend three months building something nobody asked for.

DemandScout is an [MCP](https://modelcontextprotocol.io) server and four agent skills. When you ask your AI about an idea, it searches Hacker News, GitHub, X, Product Hunt, the App Store, Stack Overflow, Reddit's communities and more **in parallel**. Add a free private search engine ([SearXNG](#the-search-route-free-with-searxng), one Docker command) and it also searches Reddit posts, Indie Hackers, Google Play and the Chrome Web Store. Then it answers with:

- **Pain points.** Posts where people wish something existed, ask for a tool, say they'd pay, want an alternative or complain. Each is tagged `#wish`, `#looking_for`, `#would_pay`, `#alternative_to`, `#complaint` or `#low_review`.
- **Competitors**, with prices, ratings, review counts, and what their users complain about.
- **Where your first users are:** live threads, communities, each subreddit's self-promotion rules and launch directories.

Every line has a link and a date, so you can check it.

<img alt="Real output of demandscout validate for a flaky-CI-tests idea" src="assets/demo.svg" width="860">

<sub>Real terminal output with free GitHub and Stack Exchange keys and a local SearXNG; trimmed to fit (rank numbers are the real ones).</sub>

It is free, runs on your machine, and works with **zero API keys**: 23 of its 31 sources need no setup at all. Free keys for GitHub and Stack Exchange raise its limits.

## Quick start

You need [uv](https://docs.astral.sh/uv/getting-started/installation/). On macOS or Linux run `curl -LsSf https://astral.sh/uv/install.sh | sh`. On Windows run `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"`.

Run the server once in a terminal before adding it to a client, so the first download doesn't hit the client's startup timeout (press Ctrl+C when it waits for input):

```bash
uvx --from git+https://github.com/Anthonysu798/demandscout demandscout
```

Want the `demandscout` command on your PATH too? Run `uv tool install git+https://github.com/Anthonysu798/demandscout`. Later, `uv tool upgrade demandscout` updates it, and `uvx --refresh …` updates the uvx copy.

### The easy way: let your AI agent install it

Paste this into Claude Code, Codex, Cursor, Gemini CLI or any agent that can run commands:

```text
Install the DemandScout MCP server (https://github.com/Anthonysu798/demandscout) for me and check that it works.

1. Check that `uv` is installed (`uv --version`). If it isn't, install it from https://docs.astral.sh/uv/.
2. Register DemandScout as an MCP server in the client you're running in. The server command is:
   uvx --from git+https://github.com/Anthonysu798/demandscout demandscout
   - Claude Code: claude mcp add --scope user demandscout -- uvx --from git+https://github.com/Anthonysu798/demandscout demandscout
   - Codex: codex mcp add demandscout -- uvx --from git+https://github.com/Anthonysu798/demandscout demandscout
   - Any other client: add {"mcpServers": {"demandscout": {"command": "uvx", "args": ["--from", "git+https://github.com/Anthonysu798/demandscout", "demandscout"]}}} to its MCP config file.
3. If this client supports Agent Skills, clone the repo to a temporary folder (git clone --depth 1 https://github.com/Anthonysu798/demandscout) and copy the four folders in its skills/ directory into the client's skills folder (Claude Code: ~/.claude/skills/). Skip this if it doesn't: the same workflows are built in as MCP prompts.
4. Run: uvx --from git+https://github.com/Anthonysu798/demandscout demandscout sources --check
   Show me which sources are ready, and which free keys or setup would unlock the rest.
5. Tell me whether I need to restart the client before the tools appear. If a desktop app can't start uvx ("spawn uvx ENOENT"), use uvx's full path from `which uvx` (Windows: `where uvx`) as the command.
```

### Or set it up yourself

<details>
<summary><img src="assets/logos/claude.svg" width="16" height="16" alt=""> <b>Claude Code</b></summary>

```bash
claude mcp add --scope user demandscout -- uvx --from git+https://github.com/Anthonysu798/demandscout demandscout
```

Skills: copy the folders in [`skills/`](skills/) into `~/.claude/skills/`.
</details>

<details>
<summary><img src="assets/logos/claude.svg" width="16" height="16" alt=""> <b>Claude Desktop</b></summary>

Settings → Developer → Edit Config, then add the server to `claude_desktop_config.json` and restart Claude. Desktop apps don't see your shell's PATH: if Claude reports `spawn uvx ENOENT`, replace `"uvx"` with the full path from `which uvx` (for example `/Users/you/.local/bin/uvx`).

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
</details>

<details>
<summary><img src="assets/logos/codex.svg" width="16" height="16" alt=""> <b>OpenAI Codex</b></summary>

```bash
codex mcp add demandscout -- uvx --from git+https://github.com/Anthonysu798/demandscout demandscout
```

Or in `~/.codex/config.toml`:

```toml
[mcp_servers.demandscout]
command = "uvx"
args = ["--from", "git+https://github.com/Anthonysu798/demandscout", "demandscout"]
```
</details>

<details>
<summary><img src="assets/logos/cursor.svg" width="16" height="16" alt=""> <b>Cursor</b></summary>

Add to `~/.cursor/mcp.json` (all projects) or `.cursor/mcp.json` (one project):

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
</details>

<details>
<summary><img src="assets/logos/vscode.svg" width="16" height="16" alt=""> <b>VS Code (GitHub Copilot)</b></summary>

Click **Install in VS Code** at the top of this page, or add the server to `.vscode/mcp.json` in your workspace (note the `servers` key):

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
</details>

<details>
<summary><img src="assets/logos/gemini.svg" width="16" height="16" alt=""> <b>Gemini CLI</b></summary>

Add to `~/.gemini/settings.json`:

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
</details>

<details>
<summary><img src="assets/logos/windsurf.svg" width="16" height="16" alt=""> <b>Windsurf, Cline and other MCP clients</b></summary>

Every MCP client takes the same stdio server. The command is `uvx`, and the arguments are `--from git+https://github.com/Anthonysu798/demandscout demandscout`. Open the client's MCP settings (Windsurf: the MCPs panel in Cascade → View raw config; Cline: MCP Servers → Configure) and add it in this shape:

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
</details>

<details>
<summary><img src="assets/logos/zed.svg" width="16" height="16" alt=""> <b>Zed</b></summary>

Zed calls MCP servers context servers. Add this to Zed's `settings.json`:

```json
{
  "context_servers": {
    "demandscout": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/Anthonysu798/demandscout", "demandscout"]
    }
  }
}
```
</details>

<details>
<summary><b>Remote clients over HTTP, and Docker</b></summary>

```bash
export DEMANDSCOUT_HTTP_TOKEN="$(openssl rand -hex 32)"
uvx --from git+https://github.com/Anthonysu798/demandscout demandscout serve --http --host 0.0.0.0 --port 8765
# or: docker build -t demandscout . && docker run -e DEMANDSCOUT_HTTP_TOKEN -p 8765:8765 demandscout
```

Clients connect to `http://<host>:8765/mcp` with the header `Authorization: Bearer <token>`. Without `--host 0.0.0.0` the server only listens on localhost, which is the safe default for testing. This mode is for **one person's own use**: the keys and the X spending cap are yours. Put HTTPS in front of it before exposing it to the internet.
</details>

<details>
<summary><b>No MCP? Use the CLI</b></summary>

```bash
uvx --from git+https://github.com/Anthonysu798/demandscout demandscout validate "habit tracker for students" --audience "university students"
uvx --from git+https://github.com/Anthonysu798/demandscout demandscout pain-points "small landlords" --json
uvx --from git+https://github.com/Anthonysu798/demandscout demandscout trending --topic ai --window week
uvx --from git+https://github.com/Anthonysu798/demandscout demandscout read "<an X, Reddit or Hacker News link>"
```

Every command takes `--json`. `demandscout doctor` tests every configured source live.
</details>

## Copy-paste prompts

Replace the `[brackets]` and paste. Each prompt names the tools to use, so it works the same in any client.

**1. Find an idea worth building**

```text
Use DemandScout to find 10 product ideas a solo developer could build in [area, e.g. developer tools for small teams].
Keep only ideas backed by real posts where people ask for a tool, complain, or say they'd pay (use pain_points and trending).
For each idea give: a one-line pitch, the 2–3 strongest links as evidence, existing competitors with prices (use competitors), and a score out of 10 using the validate-idea rubric (demand 0–3, willingness to pay 0–3, competition gap 0–2, build effort 0–2).
End with the one idea you'd pick and why.
```

**2. Validate an idea before you build it**

```text
Validate this idea with DemandScout: [your idea]. Target customer: [who].
Run validate_idea, then use read on the 2 most relevant X, Reddit or Hacker News threads to read them in full.
Score it with the validate-idea rubric (demand 0–3, willingness to pay 0–3, competition gap 0–2, build effort 0–2) and cite a link for every score.
Give me a go / pivot / drop verdict and the one change that would most improve the idea.
```

**3. Tear down the competition**

```text
Use DemandScout's competitors and pain_points tools on [idea or competitor names].
Make a table: product, price, rating and review count, what users praise, and what they complain about, with links.
Then list the 3 gaps none of them cover, and say which one a solo developer could win.
```

**4. Get your first 100 users**

```text
Use DemandScout's find_users for [product, in one line], aimed at [audience].
Give me a two-week launch plan: which communities, in what order, each one's self-promotion rule, and a draft post for the top 3 that follows those rules.
Link every community and every live thread worth replying to.
```

**5. Compare two ideas**

```text
Run DemandScout's validate_idea on both of these ideas and tell me which to build first:
A) [idea A]
B) [idea B]
Score both with the validate-idea rubric (demand 0–3, willingness to pay 0–3, competition gap 0–2, build effort 0–2), put the scores side by side, cite a link for every score, and name the deciding factor.
```

**6. Weekly brief on your niche**

```text
Give me this week's brief on [niche] using DemandScout: what's trending (trending, window "week"), notable launches (search, sources producthunt and hackernews), the loudest complaints and wishes (pain_points), and 3 opportunities.
Under 300 words, with every point linked.
```

**7. Mine one thread**

```text
Use DemandScout's read tool on [X, Reddit or Hacker News link] and pull out every request, complaint and price people mention, quoting each one with its link.
```

The four skills ([`find-an-idea`](skills/find-an-idea/SKILL.md), [`validate-idea`](skills/validate-idea/SKILL.md), [`first-100-users`](skills/first-100-users/SKILL.md), [`weekly-brief`](skills/weekly-brief/SKILL.md)) run these workflows step by step. Clients without Agent Skills get them as MCP prompts with the same names.

## What your AI gets

| Tool | What it answers |
|---|---|
| `validate_idea` | Is this idea worth it? Demand, pain points, competitors with prices and ratings, complaints about them, past launches |
| `pain_points` | What do people wish existed? Posts and reviews tagged `#wish`, `#looking_for`, `#would_pay`, `#alternative_to`, `#complaint`, `#low_review` |
| `competitors` | Who already does this, with price, rating and review counts |
| `find_users` | Where your first users are: communities, live threads, each top subreddit's self-promotion rules, launch directories |
| `trending` | What's hot this day, week or month, optionally within a topic |
| `read` | One X, Reddit or Hacker News post in full, with its replies, so the AI can quote real people |
| `search` | Everything about a query, from every source at once |
| `sources` | Which sources are ready, and what each key unlocks |

Every result ends with a `Sources:` list showing which sources answered and which were slow, rate-limited or need setup. Your AI can tell you what's missing instead of making it up.

## 31 sources, 23 with zero setup

<table>
<tr>
<td align="center" width="110"><img src="assets/logos/hackernews.svg" width="40" alt=""><br><sub>Hacker News</sub></td>
<td align="center" width="110"><img src="assets/logos/github.svg" width="40" alt=""><br><sub>GitHub</sub></td>
<td align="center" width="110"><img src="assets/logos/reddit.svg" width="40" alt=""><br><sub>Reddit</sub></td>
<td align="center" width="110"><img src="assets/logos/x.svg" width="40" alt=""><br><sub>X</sub></td>
<td align="center" width="110"><img src="assets/logos/producthunt.svg" width="40" alt=""><br><sub>Product Hunt</sub></td>
<td align="center" width="110"><img src="assets/logos/indiehackers.svg" width="40" alt=""><br><sub>Indie Hackers</sub></td>
<td align="center" width="110"><img src="assets/logos/stackoverflow.svg" width="40" alt=""><br><sub>Stack Overflow</sub></td>
</tr>
<tr>
<td align="center"><img src="assets/logos/appstore.svg" width="40" alt=""><br><sub>App Store</sub></td>
<td align="center"><img src="assets/logos/googleplay.svg" width="40" alt=""><br><sub>Google Play</sub></td>
<td align="center"><img src="assets/logos/chromewebstore.svg" width="40" alt=""><br><sub>Chrome Web Store</sub></td>
<td align="center"><img src="assets/logos/wordpress.svg" width="40" alt=""><br><sub>WordPress</sub></td>
<td align="center"><img src="assets/logos/bluesky.svg" width="40" alt=""><br><sub>Bluesky</sub></td>
<td align="center"><img src="assets/logos/mastodon.svg" width="40" alt=""><br><sub>Mastodon</sub></td>
<td align="center"><img src="assets/logos/huggingface.svg" width="40" alt=""><br><sub>Hugging Face</sub></td>
</tr>
<tr>
<td align="center"><img src="assets/logos/npm.svg" width="40" alt=""><br><sub>npm</sub></td>
<td align="center"><img src="assets/logos/pypi.svg" width="40" alt=""><br><sub>PyPI</sub></td>
<td align="center"><img src="assets/logos/devto.svg" width="40" alt=""><br><sub>DEV</sub></td>
<td align="center"><img src="assets/logos/medium.svg" width="40" alt=""><br><sub>Medium</sub></td>
<td align="center"><img src="assets/logos/betalist.svg" width="40" alt=""><br><sub>BetaList</sub></td>
<td align="center"><img src="assets/logos/replicate.svg" width="40" alt=""><br><sub>Replicate</sub></td>
<td align="center"><img src="assets/logos/arxiv.svg" width="40" alt=""><br><sub>arXiv</sub></td>
</tr>
<tr>
<td align="center"><img src="assets/logos/semanticscholar.svg" width="40" alt=""><br><sub>Semantic Scholar</sub></td>
<td align="center"><img src="assets/logos/remoteok.svg" width="40" alt=""><br><sub>Remote OK</sub></td>
<td align="center"><img src="assets/logos/weworkremotely.svg" width="40" alt=""><br><sub>We Work Remotely</sub></td>
<td align="center"><img src="assets/logos/echojs.svg" width="40" alt=""><br><sub>Echo JS</sub></td>
<td align="center"><img src="assets/logos/juejin.svg" width="40" alt=""><br><sub>Juejin</sub></td>
<td align="center"><img src="assets/logos/v2ex.svg" width="40" alt=""><br><sub>V2EX</sub></td>
<td align="center"><sub>+ Reddit archive,<br>X via x.md,<br>web search</sub></td>
</tr>
</table>

With no keys, 23 sources work. Run `demandscout sources` to see what you have. The rest need one of these, all free except the X API:

| To unlock | Set | Cost |
|---|---|---|
| Higher GitHub limits (5,000 requests an hour, 30 searches a minute) | `GITHUB_TOKEN`: a [fine-grained token](https://github.com/settings/personal-access-tokens/new) with **no** permissions | free |
| Stack Overflow at 10,000 requests a day instead of 300 | `STACKEXCHANGE_KEY` from [registering an app](https://stackapps.com/apps/oauth/register) | free |
| Bluesky search | `BLUESKY_HANDLE` + `BLUESKY_APP_PASSWORD` ([app password](https://bsky.app/settings/app-passwords)) | free |
| Semantic Scholar without the shared rate limit | `SEMANTIC_SCHOLAR_API_KEY` | free |
| Reddit, X, Indie Hackers, Google Play and Chrome Web Store through a search engine | `SEARXNG_URL` for a [private SearXNG](#the-search-route-free-with-searxng), or `BRAVE_API_KEY`, `TAVILY_API_KEY`, `EXA_API_KEY` | free with SearXNG |
| Reddit's official API | `REDDIT_CLIENT_ID` + `REDDIT_CLIENT_SECRET` from an already-approved app (Reddit stopped new API access on 2026-10-31 and closes its public API in March 2027) | free |
| X's official API | `X_BEARER_TOKEN`, capped by `X_DAILY_BUDGET_USD` (default $1 a day) | about $0.005 a post |

<details>
<summary><b>Every source, what it's used for and how it's reached</b></summary>

| Source | Used for | How it's reached | Needs |
|---|---|---|---|
| [Hacker News](https://news.ycombinator.com) | trending, search, pain, read | official API | nothing |
| [GitHub](https://github.com) | trending, search, pain, competitors | official API + trending page (robots.txt checked) | optional `GITHUB_TOKEN` |
| [Product Hunt](https://www.producthunt.com) | trending, search, competitors, launches | RSS/Atom feed | nothing |
| [Apple App Store](https://apps.apple.com) | trending, search, competitors, reviews | official API | nothing |
| [Hugging Face](https://huggingface.co) | trending, search | official API | nothing |
| [Stack Overflow](https://stackoverflow.com) | search, pain | official API | optional `STACKEXCHANGE_KEY` (keyless: 300 requests a day) |
| [Mastodon](https://joinmastodon.org) | trending, search, community | official API | nothing |
| [Bluesky](https://bsky.app) | search, pain, community | official API | `BLUESKY_HANDLE` + `BLUESKY_APP_PASSWORD` |
| [Reddit archive](https://github.com/ArthurHeitmann/arctic_shift) | communities, posting rules, read | Arctic Shift's public API (a volunteer archive of Reddit; scores lag) | nothing |
| [Reddit (official API)](https://www.reddit.com) | search, pain, community, read | official API | `REDDIT_CLIENT_ID` + `REDDIT_CLIENT_SECRET` (existing approved apps only) |
| [X via x.md](https://mdfromx.com) | search, pain, read | x.md's public API (no key) | nothing |
| [X (official API)](https://x.com) | search, pain | official API | `X_BEARER_TOKEN` (pay-per-use, capped) |
| [Reddit](https://www.reddit.com), [X](https://x.com), [Indie Hackers](https://www.indiehackers.com), [Google Play](https://play.google.com/store/apps), [Chrome Web Store](https://chromewebstore.google.com) via web search | search, pain, community, competitors | search route: a search engine's results, never the site itself | a search provider |
| [DEV](https://dev.to) | trending, search | official API | nothing |
| [Medium](https://medium.com) | trending, search | RSS/Atom feed | nothing |
| [BetaList](https://betalist.com) | trending, search, competitors | RSS/Atom feed | nothing |
| [npm](https://www.npmjs.com) | trending, search, competitors | official API | nothing |
| [PyPI](https://pypi.org) | trending, search | RSS/Atom feed | nothing |
| [WordPress plugins](https://wordpress.org/plugins/) | trending, search, competitors | official API | nothing |
| [Replicate](https://replicate.com/explore) | trending | public page (robots.txt checked) | nothing |
| [arXiv](https://arxiv.org) | trending, search | official API | nothing |
| [Semantic Scholar](https://www.semanticscholar.org) | search | official API | optional `SEMANTIC_SCHOLAR_API_KEY` |
| [Echo JS](https://www.echojs.com) | trending | official API | nothing |
| [Remote OK](https://remoteok.com) | trending, search | official API | nothing |
| [We Work Remotely](https://weworkremotely.com) | trending, search | RSS/Atom feed | nothing |
| [Juejin (稀土掘金)](https://juejin.cn) | trending | official API | nothing |
| [V2EX](https://www.v2ex.com) | trending | official API | nothing |

Dropped from the original project because they block automated access, retired their free API or served fake data: Lobsters, AlternativeTo, Hashnode, VS Code Marketplace, There's An AI For That, OpenReview, Papers with Code, Gumroad, TrustMRR, CodePen and Nitter-based Twitter.
</details>

### The search route (free with SearXNG)

Some sites can't or shouldn't be fetched directly: X, Indie Hackers, Reddit without an approved app, Google Play and the Chrome Web Store. For those, DemandScout asks a **search engine** for their public pages and returns titles, snippets and links. It never fetches those sites itself. The free option is a private SearXNG on your machine:

```bash
docker compose -f docker-compose.searxng.yml up -d
export SEARXNG_URL=http://localhost:8888
```

### Settings

Use environment variables, or the same names in lower case and without the `DEMANDSCOUT_` prefix in `~/.config/demandscout/config.toml` (so `GITHUB_TOKEN` becomes `github_token` and `DEMANDSCOUT_HTTP_TOKEN` becomes `http_token`). To use a `.env` file, set `DEMANDSCOUT_ENV_FILE=/path/to/file`; DemandScout never reads a `.env` from the current folder on its own. See [.env.example](.env.example).

## Works with

<p>
<img src="assets/logos/claude.svg" width="36" alt="Claude" title="Claude Code and Claude Desktop">&nbsp;
<img src="assets/logos/codex.svg" width="36" alt="OpenAI Codex" title="OpenAI Codex">&nbsp;
<img src="assets/logos/cursor.svg" width="36" alt="Cursor" title="Cursor">&nbsp;
<img src="assets/logos/vscode.svg" width="36" alt="VS Code" title="VS Code">&nbsp;
<img src="assets/logos/copilot.svg" width="36" alt="GitHub Copilot" title="GitHub Copilot">&nbsp;
<img src="assets/logos/gemini.svg" width="36" alt="Gemini CLI" title="Gemini CLI">&nbsp;
<img src="assets/logos/windsurf.svg" width="36" alt="Windsurf" title="Windsurf">&nbsp;
<img src="assets/logos/zed.svg" width="36" alt="Zed" title="Zed">&nbsp;
<img src="assets/logos/cline.svg" width="36" alt="Cline" title="Cline">&nbsp;
<img src="assets/logos/mcp.svg" width="36" alt="Any MCP client" title="Any MCP client">
</p>

Any client that speaks [MCP](https://modelcontextprotocol.io). Agents that load [Agent Skills](skills/) also get the four workflows. Agents with neither can run the CLI with `--json`; [AGENTS.md](AGENTS.md) tells them how.

## How it plays fair

DemandScout is built to be safe to run and safe to publish:

- **Official APIs and feeds first.** Public pages only where `robots.txt` allows them; otherwise the search route.
- **An honest User-Agent:** `DemandScout/<version> (+https://github.com/Anthonysu798/demandscout)`.
- **Polite:** per-host pacing, cached results, and retries only on 429, 502, 503 and 504, waiting as long as `Retry-After` asks.
- **Never:** fake browsers, proxy rotation, CAPTCHA solving, scraping through your logged-in sessions, or hard-coded "trending" data. (Keys you add, like a Bluesky app password, are only used with that site's official API.)
- **Spend caps:** the X API costs money, so DemandScout stops at `X_DAILY_BUDGET_USD` (default $1 a day).
- **Third-party public APIs on their terms:** x.md (5 searches a minute, no bulk collection) and the Arctic Shift archive are called sparingly and cached.

## Fast by design

Every tool asks all its sources at once, with a 6-second timeout per source and an 8-second overall budget. A full `validate_idea` takes about 7 seconds. Slow sources are reported as `timeout` and never hold up the answer. Results are cached on disk; if a source fails, its last good result from the past 7 days is shown and marked `stale`.

## FAQ

<details>
<summary><b>What is DemandScout?</b></summary>

DemandScout is a free, open-source MCP server and CLI that gives AI agents live market research. Ask your agent whether an idea is worth building and it searches up to 31 sources at once, including Hacker News, GitHub, Reddit, X, Product Hunt and the App Store. It answers with pain points, competitors, complaints and launches, each with a link and a date.
</details>

<details>
<summary><b>How do I validate a startup idea with AI?</b></summary>

Add DemandScout to your AI client, then ask: `Validate this idea with DemandScout: <your idea>`. Your agent calls `validate_idea`, reads the real posts, competitors and complaints it returns, and scores the idea with the rubric in the validate-idea workflow. Every claim in the answer links to the post it came from, so you can check it.
</details>

<details>
<summary><b>Is there an MCP server for market research and idea validation?</b></summary>

Yes. DemandScout is an MCP server built for exactly that. It gives your agent eight tools: `validate_idea`, `pain_points`, `competitors`, `find_users`, `trending`, `read`, `search` and `sources`. It works in Claude, Codex, Cursor, VS Code, Gemini CLI and any other MCP client, and as a CLI with `--json` for agents without MCP.
</details>

<details>
<summary><b>Is it free?</b></summary>

Yes. DemandScout is MIT-licensed and runs on your machine. It needs no keys. The optional keys are free, except X's official API, which is pay-per-use and capped.
</details>

<details>
<summary><b>Do I need API keys?</b></summary>

No. 23 of its 31 sources work with no setup. Free GitHub and Stack Exchange keys raise their rate limits. A free private search engine (SearXNG, one Docker command) adds Reddit posts, Indie Hackers, Google Play and the Chrome Web Store. Run `demandscout sources --check` to see what each key unlocks.
</details>

<details>
<summary><b>How do I install it?</b></summary>

Install uv, then add the server to your client. In Claude Code run: `claude mcp add --scope user demandscout -- uvx --from git+https://github.com/Anthonysu798/demandscout demandscout`. Codex, Cursor, VS Code, Gemini CLI, Claude Desktop and Zed take the same command in their MCP config. Or paste the install prompt from the site and let your agent set it up.
</details>

<details>
<summary><b>Which AI clients does it work with?</b></summary>

Any client that speaks MCP: Claude Code, Claude Desktop, OpenAI Codex, Cursor, VS Code with GitHub Copilot, Gemini CLI, Windsurf, Zed and Cline among them. Agents that load Agent Skills also get four ready-made workflows. Agents with neither can run the demandscout CLI with `--json`.
</details>

<details>
<summary><b>Which sources does it search?</b></summary>

Hacker News, GitHub, Reddit, X, Product Hunt, the Apple App Store, Google Play, Stack Overflow, Indie Hackers, Bluesky, Mastodon, DEV Community, Medium, Hugging Face, npm, PyPI, arXiv, Semantic Scholar, the Chrome Web Store, WordPress plugins and more, 31 in all. Every result says which sources answered.
</details>

<details>
<summary><b>Why not just ask ChatGPT or Claude?</b></summary>

A model on its own answers from training data that is months old, and it can't show you the thread where someone said "I'd pay for this". DemandScout fetches live posts, reviews and launches, and makes every claim link to its source, so you can check it.
</details>

<details>
<summary><b>Can it find startup ideas, not just check them?</b></summary>

Yes. `pain_points` finds posts where people wish something existed, ask for a tool, say they'd pay, want an alternative or complain, each tagged `#wish`, `#looking_for`, `#would_pay`, `#alternative_to`, `#complaint` or `#low_review`. `trending` shows what is rising in a topic, and the find-an-idea workflow asks up to three questions about you, then turns both into ideas backed by links.
</details>

<details>
<summary><b>How do I find my first users?</b></summary>

Ask your agent to find users for your idea. `find_users` returns the communities where your users talk, live threads you could answer today, each top subreddit's self-promotion rules and the launch directories that fit. The first-100-users workflow turns that into a launch plan with drafts that respect each community's rules.
</details>

<details>
<summary><b>How fast is it?</b></summary>

Every tool asks all its sources at once, with a 6-second timeout per source and an 8-second overall budget. A full `validate_idea` takes about 4 to 7 seconds. Slow sources are reported as `timeout` and never hold up the answer, and results are cached on disk.
</details>

<details>
<summary><b>Does it scrape or get around blocks?</b></summary>

No. It uses official APIs and feeds, reads public pages only where `robots.txt` allows, and reaches sites that block bots only through a search engine's results.
</details>

<details>
<summary><b>Where does my data go?</b></summary>

Nowhere but the sources it queries. Your keys stay in your environment or config file. The cache is on your disk. There's no account and no telemetry.
</details>

<details>
<summary><b>Some sources say <code>needs_setup</code> or <code>rate_limited</code>. Is it broken?</b></summary>

No. Every result lists which sources answered. `needs_setup` names the free key or setup that turns the source on. `rate_limited` and `timeout` mean the source was busy, and other sources still answered.
</details>

## Contributing

Issues and pull requests are welcome. New sources are especially wanted: each one is a module in `src/demandscout/sources/` plus a test with a recorded fixture, and it must follow the [access policy](CONTRIBUTING.md).

```bash
uv sync --extra dev
uv run pytest            # unit + recorded-fixture tests, no network
uv run pytest -m live    # live end-to-end tests
uv run ruff check .
```

## Roadmap

- PyPI release, so `uvx demandscout` works without the GitHub URL.
- A listing in the official MCP Registry.
- Google Trends, once Google's official Trends API leaves its closed alpha.
- More app stores and review sources.

## Credits

DemandScout started as a fork of [mcp_server_trending](https://github.com/Talljack/mcp_server_trending) by Talljack (MIT). It was rebuilt with a new architecture, new tools and an access policy, and the original history is kept in this repository. X posts are read through [x.md](https://mdfromx.com)'s public API. Keyless Reddit reading follows the approach of [reddit-mcp-server](https://github.com/jordanburke/reddit-mcp-server) by Jordan Burke, using the [Arctic Shift](https://github.com/ArthurHeitmann/arctic_shift) archive. Source logos come from [Simple Icons](https://simpleicons.org) (CC0). They are trademarks of their owners, shown only to name each source and client, and imply no endorsement.

MIT licensed. See [LICENSE](LICENSE).
