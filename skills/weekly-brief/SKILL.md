---
name: weekly-brief
description: Use when someone wants a recurring or one-off summary of what's moving in a niche (new launches, rising topics, complaints, competitor moves) — produces a short weekly market brief from DemandScout data.
---

# Weekly market brief

A brief someone can read in three minutes on Monday morning.

## Steps

1. **Niche.** If none is given, ask for one (for example "AI coding tools", "habit apps", "Ontario landlords").
2. **Collect** (all with the niche as topic/query):
   - `trending` with `window: "week"`,
   - `pain_points`,
   - `search` limited to launch sources: `sources: ["producthunt", "hackernews"]`,
   - `competitors` if the user named their own product or rivals.
3. **Select.** Keep only items from the last 7–10 days where dates exist. Merge duplicates.

## Output

- **This week in one line.**
- **Rising** (3–5 bullets, each with a link and why it matters).
- **New launches** (up to 5, with links).
- **What people are asking for** (3–5 pain points with links).
- **One opportunity** worth a closer look, and the next step.
- Sources that were unavailable, in one line.
