---
name: DemandScout
description: A surveyor's field sheet in daylight. Warm white paper, ink type, moss contour lines, graph paper under the evidence, and one signal orange benchmark for every real post.
colors:
  paper: "#FBFBF8"
  card: "#FFFFFF"
  sunk: "#F3F4EF"
  ink: "#0C0F0D"
  ink-2: "#464E48"
  ink-3: "#67706A"
  line: "rgb(12 15 13 / .08)"
  line-2: "rgb(12 15 13 / .14)"
  signal: "#FF5B3A"
  signal-ink: "#C4391A"
  signal-soft: "#FFF0EA"
  moss: "#5B7C4B"
  moss-soft: "#EEF3E8"
  contour: "rgb(91 124 75 / .34)"
  contour-index: "rgb(91 124 75 / .6)"
  sky: "#2563D8"
  highlight: "#FFD9CD"
typography:
  display:
    family: Bricolage Grotesque
    size: clamp(42px, 7.2vw, 96px)
    weight: 700
    lineHeight: 0.98
    letterSpacing: -0.042em
  title:
    family: Bricolage Grotesque
    size: clamp(34px, 4.8vw, 60px)
    weight: 700
    lineHeight: 1.04
    letterSpacing: -0.032em
  body:
    family: Bricolage Grotesque
    size: 16-18px
    weight: 400
    lineHeight: 1.55-1.6
  label:
    family: Red Hat Mono
    size: 11-13px
    weight: 400
rounded:
  control: 9-10px
  button: 12px
  tabs: 12px
  card: 18-22px
  window: 20px
  stage: 24px
  close: 32px
  pill: 999px
spacing:
  page: 20px (phones), 32px (from 640px)
  max: 1200px
  section: 96px (phones), 128px (from 640px)
components:
  button-primary: ink fill, white text, shadow-btn, scale .97 on press
  button-secondary: white card, hairline ring, ink text
  window: white card, shadow-window, 44px title bar with three neutral dots
  bento-card: white card, shadow-card, cursor-following neutral light on hover
---

# DemandScout design system

The landing page lives in `site/` (Vite, React 19, Tailwind v4, Radix, GSAP). Tokens are in `site/src/index.css` under `@theme`.

## 1. Overview

**Creative north star: the field sheet.** DemandScout surveys what people actually posted before you build. The page is a surveyor's sheet in daylight: warm white paper, ink type, graph paper under the evidence, moss contour lines, and a red-orange benchmark triangle on every real post. The chrome stays quiet so the two moments carry the colour: the hero's live product window replaying a recorded `validate_idea` run, and the evidence map where each post lights its benchmark.

- **Character:** exact, candid, quick.
- **Signature:** the benchmark triangle (`Mark`), used only for real posts and for the brand.
- **Fonts:** Bricolage Grotesque (400 and 700 only) carries everything; Red Hat Mono for commands, tags and metadata. No serif.
- **Depth:** white cards on paper, 1px hairline rings, soft neutral shadows. No glows, no hue gradients.

## 2. Colours

- **Ground:** `paper` for the page, `card` for raised surfaces and alternating bands, `sunk` for wells, tab lists and quiet pills.
- **Text:** `ink`, `ink-2` for body, `ink-3` for meta. Three roles, nothing in between.
- **Signal** is the one accent: benchmark marks, numbered find circles and the `$` prompt. `signal-ink` is its text shade on light grounds (tags), `signal-soft` its tint, `highlight` the hand-drawn marker under the hero idea.
- **Moss** belongs to the terrain: contours, the `validate_idea` call chip, the "ready" bar.
- **Sky** means time and focus: the survey pulse and waiting sight lines, the phone playhead, and the keyboard focus ring.
- **Ink as ground** appears once, in the closing panel.
- **Primary actions are ink**, not orange. The orange stays rare so a benchmark always reads as evidence.

## 3. Typography

| Role | Style |
|---|---|
| Hero question | `.display`, clamp(42px, 7.2vw, 96px), the idea is an editable span with a marker highlight; "worth building?" in `ink-3` |
| Section titles | `.title`, clamp(34px, 4.8vw, 60px) |
| Close | `.display`, clamp(38px, 6vw, 76px) |
| Lede | 17-18px, `ink-2`, max 60ch |
| Card titles | 17-22px bold, -0.015 to -0.025em |
| Figures | tabular, bold, -0.03 to -0.04em |
| Meta, tags, commands | Red Hat Mono 11-13px |

Sentence case everywhere. No uppercase tracked labels, no italics for emphasis.

## 4. Elevation

- `shadow-card`: hairline ring plus a short soft drop, for cards and lists.
- `shadow-window`: inset top highlight, ring, and two long soft drops, for the hero window, the active find, install tabs and the close panel.
- `shadow-btn`: the dark primary button.
- The nav is the only blurred surface, and only once the page has scrolled.

## 5. Components and layout

- **Nav:** fixed, transparent at the top, white blur with a hairline once scrolled. Links, then one "Star on GitHub" ink button. Phones get a menu button.
- **Hero:** release pill, editable question, lede, dark install pill with copy, "Other clients", three recorded-run chips. A faint contour field drawn in behind the copy. The product window rises under it and untilts as you scroll (rotateX 16 to 0, scale .94 to 1).
- **Live window:** three columns from 1024px (conversation, source lanes, contour map). Phones keep the conversation and the map. An unknown idea shows the `validate` command for it.
- **Source strip:** two rows of source chips that slide in opposite directions with the scroll.
- **How it works (the survey station):** pinned for 3800px on desktop with motion allowed. Act 1 draws the station: rings, one sight line per asked source, radial labels. Act 2 sends one sky pulse out to all of them, then each answer travels back along its sight line and lands at the time it really took in the recorded run; the centre clock and post count follow. Act 3 shrinks the station away, the contour terrain takes its place and the eight strongest posts drop onto it as benchmarks. A step rail on the left fills per act. Phones, tablets and reduced motion get the three steps stacked.
- **Manifesto:** one large sentence after the source strip. Its words fill with ink as you scroll and "what people actually posted" gets the hero's marker highlight.
- **Evidence:** five tallies, eight finds beside a sticky contour map on graph paper; hovering, focusing or scrolling to a find lights its benchmark and the map's camera glides (scale 1.55) to centre it. Competitors list and complaint cards below.
- **Tools:** six-column bento of the eight tools, each built from this run's data (counts, tag pills, competitor rows, a source grid, a readiness bar).
- **Film, Install (Radix tabs for seven clients), Prompts (carry the idea), Plays fair, FAQ (Radix accordion, sticky heading; closed answers stay in the HTML), Footer.** The film is shot on the same white paper, moss contours and signal benchmarks as the page; the idea gets the marker highlight instead of a serif.
- **Close:** the one night panel. Ink ground, white contours drawn in, signal mark. As it scrolls in, its clip-path opens from the 1200px column to full bleed with square corners.

## 6. Motion

- One curve: `--ease-out` cubic-bezier(.22, .8, .24, 1). GSAP defaults to power3.out, .7s.
- Hero: each headline word rises from behind its own baseline (masked, expo.out), the idea resolves from a 14px blur, the marker highlight draws in, then the window replays the run.
- Section titles rise line by line out of a mask (SplitText). The nav carries a 2px ink scroll-progress line.
- Sections: `[data-up]` elements fade and lift 22px once, in batches.
- Hover: colour, surface and shadow changes; small arrows nudge 2px; buttons scale .97 on press.
- **Reduced motion:** nothing is hidden or animated, the run shows its final state, the strip wraps, the manifesto is fully inked, the close stays a contained card, and "How it works" uses the stacked layout.

## 7. Responsive

Tailwind breakpoints: `sm` 640, `md` 768, `lg` 1024. Everything is single column under 768. `?og` renders the 1280×640 social preview (`assets/social-preview.png`).

## 8. Do and don't

- Do let real data fill every preview; never placeholder numbers.
- Do keep orange for benchmarks and evidence.
- Do keep commands copyable and in mono.
- Don't add glows, gradient text, blobs or hue gradients.
- Don't use 500-weight Bricolage (it isn't loaded), uppercase labels or italics.
- Don't animate layout properties; use transform and opacity.
