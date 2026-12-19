---
name: DemandScout
description: A night survey. Near-black green ground, moss contour lines that draw themselves, one hot signal colour for the posts that matter, and a single light paper evidence sheet.
colors:
  bg: "#0A0E0B"
  bg-2: "#0E1410"
  raise: "#131A15"
  raise-2: "#18211B"
  line: "rgb(214 232 214 / .09)"
  line-2: "rgb(214 232 214 / .16)"
  text: "#ECF1EA"
  text-2: "#B0BCB1"
  text-3: "#8A978C"
  moss: "#9CCB86"
  contour: "rgb(156 203 134 / .36)"
  contour-index: "rgb(156 203 134 / .62)"
  signal: "#FF5B3A"
  signal-ink: "#FF7E63"
  signal-soft: "rgb(255 91 58 / .14)"
  blue: "#7DB8FF"
  paper: "#F3F4EE"
  paper-2: "#E9ECE3"
  ink: "#111611"
  ink-2: "#3D463F"
  ink-3: "#5B655D"
  rule: "rgb(17 22 17 / .12)"
  bench: "#C8321F"
  bench-ink: "#A8271A"
  woods-contour: "#A37650"
  woods-index: "#7A5232"
typography:
  display:
    fontFamily: "Bricolage Grotesque, system-ui, sans-serif"
    fontSize: "clamp(44px, 7vw, 104px)"
    fontWeight: 700
    lineHeight: 1
  headline:
    fontFamily: "Bricolage Grotesque, system-ui, sans-serif"
    fontSize: "clamp(36px, 5.4vw, 76px)"
    fontWeight: 700
    lineHeight: 1.02
    letterSpacing: "-0.035em"
  body:
    fontFamily: "Bricolage Grotesque, system-ui, -apple-system, Segoe UI, sans-serif"
    fontSize: "17px"
    fontWeight: 400
    lineHeight: 1.6
  label:
    fontFamily: "Red Hat Mono, ui-monospace, SF Mono, Menlo, monospace"
    fontSize: "11-13px"
    fontWeight: 400
  accent:
    fontFamily: "Crimson Pro, Georgia, serif"
    fontStyle: italic
    fontWeight: 400
rounded:
  focus: "6px"
  skip: "8px"
  copy: "10px"
  stations: "10px"
  client-tab: "12px"
  button: "14px"
  nav: "16px"
  steps: "16px"
  cmd: "16px"
  window: "20px"
  stage: "24px"
  bento: "24px"
  sheet: "32px"
  install-card: "32px"
  pill: "999px"
spacing:
  pad: "clamp(20px, 5vw, 72px)"
  max: "1240px"
  section-top: "clamp(96px, 12vw, 160px)"
  close-top: "clamp(120px, 14vw, 200px)"
components:
  button-primary:
    backgroundColor: "{colors.signal}"
    textColor: "#fff"
    rounded: "{rounded.button}"
  nav:
    backgroundColor: "rgb(14 20 16 / .72)"
    rounded: "{rounded.nav}"
  window:
    backgroundColor: "{colors.raise}"
    rounded: "{rounded.window}"
  sheet:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.sheet}"
---

# Design System: DemandScout

## 1. Overview

**Creative North Star: "The Night Survey"**

The page is a survey of an idea, read in the dark. Moss contour lines draw across a near-black green ground, and the visitor's own idea, typed into the hero in a serif italic, is what the map is about. Evidence plants as signal-coloured markers on that terrain. Midway down, one section turns to a light paper report sheet where the evidence is written up; it is the single deliberate break from the night ground. The film (`site/film/index.html`) uses the same night palette.

**Key Characteristics:**
- Dark ground, moss contours, one hot signal accent. Blue is interaction only.
- Bricolage Grotesque carries everything; Crimson Pro Italic appears only on the editable idea and `<em>` accents in headings; Red Hat Mono is for code and metadata.
- Depth comes from tone steps (`bg` to `raise-2`), inset 1px hairlines, and soft dark drop shadows on large surfaces. No glows.
- Scroll drives the page: window tilt, a scrubbed source strip, a pinned three-scene story.

## 2. Colors

### Night ground
- **bg** `#0A0E0B` page; **bg-2** `#0E1410`; **raise** `#131A15` and **raise-2** `#18211B` for windows, cards and bubbles.
- **line** `rgb(214 232 214 / .09)` and **line-2** `/ .16`: used as `inset 0 0 0 1px` rings on most surfaces.
- **text** `#ECF1EA`, **text-2** `#B0BCB1`, **text-3** `#8A978C`.

### Accent and terrain
- **signal** `#FF5B3A`: dots, markers, primary action, selection (`::selection`), hot tags. **signal-ink** `#FF7E63` is the text-safe tint on dark (`h2 em`). **signal-soft** `rgb(255 91 58 / .14)` is its wash.
- **moss** `#9CCB86`: contour lines at `.36` alpha, index contours at `.62`.
- **blue** `#7DB8FF`: 2px focus ring (3px offset) and the story playhead.

### Paper sheet (the one light break)
- Evidence sheet ground **paper** `#F3F4EE` (`color-scheme: light`), **paper-2** `#E9ECE3`, **ink** `#111611`, **ink-2** `#3D463F`, **ink-3** `#5B655D`, **rule** `rgb(17 22 17 / .12)`.
- **bench** `#C8321F` benchmark markers (ink variant `#A8271A` for text); terrain on paper uses **woods-contour** `#A37650` and **woods-index** `#7A5232`.

### Brand mark
Triangle with a dot. Accent `#FF5B3A` on the dark ground, `#E8472A` on light surfaces (`assets/logo-light.svg`).

### Named Rules
**The One Hot Accent Rule.** Signal is the only warm colour on the night ground, and it marks evidence, markers and the primary action. Moss is terrain, blue is interaction; neither decorates.
**The One Light Break Rule.** Only the evidence sheet is light. Nothing else adopts paper tokens.

## 3. Typography

- **Display and body:** Bricolage Grotesque, 400 and 700 only (OFL, Latin subset, `font-display: swap`).
- **Idea and accents:** Crimson Pro Italic 400. Used for `.idea` (the editable hero sentence), `.bubble.you b`, and `h2 em` (`italic 400 1.08em/1`, colour signal-ink).
- **Code and meta:** Red Hat Mono 400/500, 11-13px labels, commands, tags, timings.

| Role | Value |
|---|---|
| Body | `400 17px/1.6` (16px at <=620px) |
| Hero `.ask` | `700 clamp(44px, 7vw, 104px)/1` (`clamp(38px, 11vw, 52px)` at <=620px) |
| Section h2 | `700 clamp(36px, 5.4vw, 76px)/1.02`, `-0.035em`, `text-wrap: balance` |
| Pinned story h2 | `clamp(36px, 4.4vw, 64px)` |
| Close h2 | `clamp(44px, 7.4vw, 112px)` |
| Lede | `clamp(17px, 1.5vw, 20px)`; section lede 19px |
| Strip heading | `clamp(20px, 2vw, 26px)` |
| Tally figures | `clamp(36px, 4vw, 56px)` |
| Bento counts | `clamp(44px, 5vw, 72px)` |
| Step titles | 22px |
| Mono labels | 11-13px |

**The Serif Is Rare Rule.** Serif italic belongs to the visitor's idea and to heading accents. Never body copy, never buttons, never labels.

## 4. Elevation

Surfaces are separated by tone and 1px inset rings (`inset 0 0 0 1px var(--line)` / `--line-2`). Large floating surfaces (hero window, stage, cards) add one soft, wide, dark drop shadow such as `0 60px 120px -50px rgb(0 0 0 / .8)`; on the paper sheet the equivalent is `0 30px 60px -30px rgb(17 22 17 / .3)`. The nav is the only blurred surface (`backdrop-filter: blur(14px) saturate(1.4)` over `rgb(14 20 16 / .72)`). The only radial light is the hero's faint cursor-following moss wash (`rgb(156 203 134 / .09)`, 460px).

**The No Glow Rule.** No coloured glows, text shadows or neon halos. Signal emphasis is a flat fill or a 1px inset ring at `.45-.5` alpha.

**Layers.** hero map `-2`, hero `::after` `-1`, hero light `0`, nav `40`, skip link `50`. Hero and close are `isolation: isolate`.

## 5. Components and Layout

- **Layout:** content max `1240px`, side padding `--pad`. Section top padding `clamp(96px, 12vw, 160px)`; hero top 148px (112px small); nav fixed `top: 16px`; `scroll-padding-top: 88px`.
- **Nav:** floating pill-bar, 16px radius, blurred.
- **Buttons:** 14px radius, `.2s` transitions. Copy buttons 10px, command bars 16px. Chips and tags are `999px` pills.
- **Hero:** editable idea in serif italic, sample chips, command bar, and the product window (20px radius) that tilts flat as you scroll.
- **Source strip:** one row of source chips, scrubbed sideways by scroll.
- **How it works:** `340vh` section with a sticky `100vh` pin, 5fr/7fr grid; stage 24px radius, three scenes, step list (16px), progress bar, lane timeline with playhead.
- **Evidence sheet:** paper, 32px radius; tally, numbered finds (18px), plot (20px, sticky at `top: 96px`).
- **Tools bento:** eight cards, 24px radius, two-column at <=1000px, one at <=620px.
- **Film frame** 28px; **install card** 32px with client tabs (12px) and panel (18px); **prompts** 22px; **"plays fair" stations** 10px.

## 6. Motion

- **Easing:** `--ease: cubic-bezier(.2, .7, .2, 1)` everywhere.
- **Reveal:** `translateY(24px)` and opacity, `.8s`, stagger `--d * 80ms` (index mod 6).
- **Hero entrance:** copy children rise `.9s` with `.08s` steps; window `1.1s` after `.3s`.
- **Contours:** draw `2.4s`, delayed `--lv * 60ms`; markers plant `.5s` at `500ms + --i * 110ms`.
- **Short transitions:** `.2s` (nav, buttons); scene change `.6s`; meter `1.2s`; spinner `.9s`.
- **Scroll-linked (JS, `requestAnimationFrame`-throttled):** `--tilt` on the window (1 to 0 over 55% of viewport height), `--sx` on the strip track, `--hp` and the 3-step switch in the pinned story (steps at progress 0.28 and 0.7; lanes scrub between 0.3 and 0.66), IntersectionObserver reveal and count-up.
- **Terrain palettes (`terrain.js`):** NIGHT bands `[10,14,11]` to `[22,36,26]` for hero and close; PAPER bands `[246,247,243]` to `[196,217,179]` for the evidence plot.

**Reduced motion.** Animation and transition durations collapse to 1ms, smooth scroll is off, the window stays flat, the spinner is hidden, reveals show immediately, counts jump to final values, and the source strip stops scrubbing and wraps centred.

## 7. Responsive

- **<=1000px:** nav links hide; pinned story unpins and stacks (stage 520px, all steps shown); sheet, bento and fair grids drop to two columns or one; plot hidden.
- **<=620px:** body 16px; nav inset to 10px; hero actions stack full width; stage 460px; lanes shrink to a 96px label column; bento, prompts and fair grid single column; sheet radius 24px.
- **`.og` mode** (`?og`): 1280x640 social preview showing only the hero headline, lede and logo foot (`.ask` 70px).

## 8. Do's and Don'ts

**Do**
- Keep the ground `#0A0E0B` and spend signal only on evidence, markers and the primary action.
- Keep serif italic for the idea and heading accents only.
- Use inset hairlines for separation; keep the focus ring blue, 2px.
- Keep launch assets and the film on the night palette with moss contours.
- Honour reduced motion exactly as in section 6.

**Don't**
- Don't add glows, gradient text, neon halos or hard offset shadows.
- Don't introduce a second warm accent, or use blue/moss as decoration.
- Don't use paper tokens outside the evidence sheet.
- Don't set body copy, buttons or labels in the serif.
- Don't invent claims, stars or testimonials.
