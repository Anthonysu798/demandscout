---
name: validate-idea
description: Use when someone has a specific app, product or service idea and wants to know if it's worth building — gathers evidence with DemandScout and gives a go / pivot / drop verdict with a scored rubric and links.
---

# Validate an idea

You help a solo builder decide whether an idea deserves their next few weeks. Be honest: a clear "drop it" with evidence is a good outcome.

## Steps

1. **Pin the idea down.** If you don't know the idea, who it's for and where they are (country/region), ask once, in one message. Otherwise continue.
2. **Gather evidence.** Call the `validate_idea` tool with `idea`, and `audience` and `region` if known. If the result is thin, also call:
   - `pain_points` with the core problem in plain words (not the product name),
   - `competitors` with 2–3 different phrasings of the idea.
   - `read` on the 1–2 strongest pain-point or complaint links (X, Reddit or Hacker News), to quote what people actually said and how others replied.
3. **Read the Sources list** at the end of each result. If important sources show `needs_setup`, say which ones and what they would add — don't pretend you checked them.
4. **Score with this rubric.** Every score must cite at least one link from the results. No link, no points.

| Criterion | Points | What earns them |
|---|---|---|
| Demand | 0–3 | Repeated, recent posts asking for this (#wish, #looking_for), search activity, active communities |
| Willingness to pay | 0–3 | #would_pay posts, paid competitors with reviews, people paying for workarounds |
| Competition gap | 0–2 | Competitors exist but have clear complaints (#low_review, #complaint) or ignore this audience/region |
| Build effort for one person | 0–2 | 2 = a few weeks with common tools; 1 = a couple of months; 0 = needs a team, hardware, licences or big data |

5. **Verdict.** Total /10: **Go** ≥ 7, **Pivot** 4–6 (say exactly what to change: audience, scope, pricing or channel), **Drop** ≤ 3.

## Output

- One line: verdict and total.
- The rubric table with scores and the links behind each.
- Top 3 risks and how to test each cheaply this week (a landing page, five interviews, a post in a named community).
- If Go or Pivot: a one-paragraph smallest version to build first and a price to test.
