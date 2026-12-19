# Open-source launch: README, prompts, logos and repo files

## Why

DemandScout is ready to use (v0.3.2, 31 sources, 8 tools, 4 skills), but the repo doesn't sell it. It is hidden from GitHub search because GitHub still lists it as a fork of `Talljack/mcp_server_trending`: `gh search repos demandscout` returns nothing. Its README is a reference manual with no visual identity, no one-click installs and no ready-to-paste prompts. The goal is a repo that a developer landing from Hacker News, Reddit or an AI answer understands in 10 seconds, installs in 60, and gets value from on the first prompt.

## Goals

- A README that leads with the outcome ("what should I build, and who do I sell it to?"), shows real output, and gets people from landing to a working first prompt in under a minute.
- Copy-paste prompts: one that installs DemandScout through the reader's own coding agent, and one per workflow (find an idea, validate, competitor teardown, first 100 users, weekly brief, read a thread).
- Provider logos: a logo wall of the sources and one of the supported AI clients, from Simple Icons (CC0), stored in the repo, with lettered tiles where no icon exists.
- The files a serious open-source project has: code of conduct, security policy, issue and PR templates, `llms.txt` for agents, and a social preview image.

## Non-goals

- Publishing to PyPI or the MCP registry. Both are the owner's call. They are listed in the launch checklist.
- Changing the repo's fork status, visibility or settings. Detaching the fork needs the owner (GitHub Support or the settings page). It is listed as launch step 1.
- Inventing numbers: every count, time or output in the README comes from a real run.

## Anti-goals

- Hype copy ("revolutionary", "10x"), emoji walls or badges that say nothing.
- Logos implying endorsement. Logos are only used to name a source or client, with a trademark note.
- Hotlinked images that break when a CDN changes.

## Approaches

1. **Rewrite the README in place, with SVG assets in `assets/`.** This was picked: everything renders on GitHub with no build step, dark and light versions use `<picture>`, and the logos can't break.
2. A docs site (GitHub Pages) with a short README. This was rejected for now: it adds a second thing to keep up to date before there are users, and AI engines and GitHub search index the README.
3. Shields.io badges with `logo=` parameters for the logo wall. This was rejected: they're hotlinked, they render as badges rather than a logo wall, and some brands are missing.

## Decisions

- The hero is the logo (light and dark), a one-line promise, badges (CI, release, license, Python, MCP), install buttons and a real terminal render of `demandscout validate` made from actual output with `rich`.
- Install: a VS Code one-click button via `vscode.dev/redirect` (confirmed in VS Code's docs). Commands for Claude Code, Codex and Gemini CLI, and JSON for Claude Desktop, Cursor, Windsurf and others. There's no Cursor button, because its install-link format couldn't be confirmed from the docs.
- Each prompt is a fenced block so GitHub shows a copy button.
- Logos are 64×64 tiles: a white rounded square holding the brand glyph in brand colour, readable on dark and light themes.

## Left to the builder

The exact copy, the order of sections after the hero, and the issue-template fields.
