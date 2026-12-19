import { RUNS, SOURCES } from "./data/runs.js";
import { NS, NAMES, LANE, clean, esc, drawMap, NIGHT } from "./terrain.js";

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const OG = new URLSearchParams(location.search).has("og");
if (OG) document.documentElement.classList.add("og");
const reduce = OG || matchMedia("(prefers-reduced-motion: reduce)").matches;
const pinned = () => matchMedia("(min-width: 1001px)").matches;
const REPO = "git+https://github.com/Anthonysu798/demandscout";
const GLYPH = new Set(["hackernews","github","producthunt","appstore","huggingface","stackexchange","mastodon","bluesky","reddit","reddit_archive","x","x_md","indiehackers","x_web","reddit_web","googleplay","chromestore","devto","medium","npm","pypi","wordpress","replicate","arxiv","semanticscholar","juejin","v2ex"]);
const TAGS = ["wish", "looking_for", "would_pay", "alternative_to", "complaint", "low_review"];
const fmtDate = (d) => d ? new Date(d + "T00:00:00Z").toLocaleDateString("en", { month: "short", year: "numeric", timeZone: "UTC" }) : "";
const glyph = (id, cls = "") => GLYPH.has(id) ? `<svg class="${cls}" aria-hidden="true"><use href="assets/icons.svg#i-${id}"/></svg>` : `<span class="noglyph ${cls}" aria-hidden="true"></span>`;
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const answered = (run) => run.statuses.filter((s) => s.status === "ok").length;
const asked = (run) => run.statuses.filter((s) => s.status !== "needs_setup");

/* ---------- state ---------- */
let current = RUNS[0];
const norm = (s) => s.trim().toLowerCase().replace(/\s+/g, " ");
const findRun = (text) => RUNS.find((r) => norm(r.idea) === norm(text)) || (norm(text) === norm("a tool that turns flaky CI failures into GitHub issues") ? RUNS[0] : null);

/* ---------- night maps ---------- */
function night(svg, run, cfg) {
  if (!svg) return [];
  svg.classList.toggle("drawn", !reduce);
  return drawMap(svg, run, { bands: NIGHT, grid: false, labels: false, seed: 7, step: 14, ...cfg });
}
function heroMap(run) {
  const wide = OG || innerWidth > 900;
  night($("#terrain"), run, wide
    ? { W: 1600, H: 1000, region: { x: 120, y: 120, w: 1360, h: 760, cols: 4 }, step: 14 }
    : { W: 800, H: 1400, region: { x: 60, y: 120, w: 680, h: 1100, cols: 2 }, step: 16 });
  night($("#close-map"), run, { W: 1600, H: 900, region: { x: 160, y: 120, w: 1280, h: 660, cols: 4 }, seed: 19, step: 16 });
}
function stageMap(run) {
  const svg = $("#stage-map");
  night(svg, run, { W: 800, H: 800, region: { x: 80, y: 90, w: 430, h: 620, cols: 2 }, labels: true, step: 10, k: 1.35 });
  svg.setAttribute("preserveAspectRatio", "xMidYMid slice");
}

/* ---------- product window ---------- */
function windowRun(run, typed) {
  const w = $("#window");
  $("#w-ask").textContent = `Validate this idea with DemandScout: ${typed}`;
  if (!run) {
    $("#w-sources").textContent = "not recorded on this page";
    $("#w-tally").innerHTML = "";
    $("#w-finds").innerHTML = `<li style="--i:0"><span class="n">→</span><span>Install DemandScout and ask your agent. It takes about four seconds.</span></li>`;
    requestAnimationFrame(() => w.classList.add("live"));
    return;
  }
  const slow = Math.max(...asked(run).map((s) => s.ms));
  $("#w-sources").innerHTML = `${asked(run).length} sources · ${(slow / 1000).toFixed(1)} s · ${answered(run)} answered`;
  const c = run.counts;
  $("#w-tally").innerHTML = [[c["Pain points"], "pain points"], [c["Competitors"], "competitors"], [c["Complaints about competitors"], "complaints"], [c["Launches"], "launches"]]
    .map(([n, l]) => `<div><dt data-n="${n}">${n}</dt><dd>${l}</dd></div>`).join("");
  $("#w-finds").innerHTML = run.pain.slice(0, 5).map((p, i) => `<li style="--i:${i}"><span class="n">${i + 1}</span><a href="${esc(p.url)}" rel="noopener">${esc(p.title)}</a><span class="t">#${esc(p.tag || "post")} · ${esc(NAMES[p.source] || p.source)}</span></li>`).join("");
  w.classList.remove("live");
  requestAnimationFrame(() => requestAnimationFrame(() => w.classList.add("live")));
}
function tilt() {
  const w = $("#window");
  const t = reduce ? 0 : clamp(1 - scrollY / (innerHeight * 0.55));
  w.style.setProperty("--tilt", t.toFixed(3));
}

/* ---------- source marquee ---------- */
function marquee() {
  const row = SOURCES.map((s) => `<span class="chipsrc">${glyph(s.id)}${esc(LANE[s.id] || s.name)}</span>`).join("");
  $("#marquee").innerHTML = row;
}
function stripScroll() {
  // The source row slides sideways as the page scrolls past it, so every source passes the eye once.
  if (reduce) return;
  const strip = $(".marquee"), track = $("#marquee"), r = strip.getBoundingClientRect();
  if (r.bottom < 0 || r.top > innerHeight) return;
  const p = clamp((innerHeight - r.top) / (innerHeight + r.height));
  track.style.setProperty("--sx", `${(-(track.scrollWidth - strip.clientWidth) * p).toFixed(1)}px`);
}

/* ---------- how it works ---------- */
function lanes(run) {
  const list = asked(run).sort((a, b) => a.ms - b.ms).slice(0, 16);
  $("#lanes").innerHTML = list.map((s) => {
    const at = Math.min(1, s.ms / 8000);
    const lbl = s.status === "ok" ? `${(s.ms / 1000).toFixed(1)} s · ${s.count} found` : `${(s.ms / 1000).toFixed(1)} s · ${s.status.replace("_", " ")}`;
    return `<div class="lane" style="--at:${at}" data-ms="${s.ms}"><span class="name">${esc(LANE[s.id] || s.id)}</span><span class="bar"><span class="fill"></span><span class="dot${s.status === "ok" ? "" : " empty"}"></span><span class="lbl${at > .62 ? " left" : ""}">${lbl}</span></span></div>`;
  }).join("");
  $("#s0-idea").textContent = run.idea;
  $("#s0-n").textContent = asked(run).length;
}
function playLanes(p) {
  const now = p * 8000;
  $(".s1").style.setProperty("--p", p.toFixed(4));
  $("#playhead").style.setProperty("--p", p.toFixed(4));
  $("#clock").textContent = `${(now / 1000).toFixed(1)} s`;
  $$("#lanes .lane").forEach((l) => {
    const ms = +l.dataset.ms;
    l.style.setProperty("--grow", clamp(now / ms).toFixed(3));
    l.style.setProperty("--seen", now >= ms ? 1 : 0);
  });
}
let step = -1;
function setStep(i) {
  if (i === step) return;
  step = i;
  $$(".steps li").forEach((li) => li.classList.toggle("on", +li.dataset.step === i));
  $$(".scene").forEach((s, k) => s.classList.toggle("on", k === i));
  if (i === 2) stageMap(current);
}
function howScroll() {
  if (!pinned()) return;
  const sec = $("#how"), r = sec.getBoundingClientRect();
  const p = clamp(-r.top / (sec.offsetHeight - innerHeight));
  $("#how-bar").parentElement.style.setProperty("--hp", p.toFixed(3));
  setStep(p < .28 ? 0 : p < .7 ? 1 : 2);
  playLanes(reduce ? 1 : clamp((p - .3) / .36));
}
let cycle;
function howCycle() {
  // Stacked layout: the stage plays the three scenes on a timer while it is on screen.
  const stage = $(".stage");
  new IntersectionObserver(([e]) => {
    clearInterval(cycle);
    if (!e.isIntersecting || pinned()) return;
    let i = 0, t0 = 0;
    const tick = () => {
      setStep(i);
      if (i === 1) {
        t0 = performance.now();
        const run = (now) => { const p = clamp((now - t0) / 2600); playLanes(reduce ? 1 : p); if (p < 1 && step === 1) requestAnimationFrame(run); };
        requestAnimationFrame(run);
      }
      i = (i + 1) % 3;
    };
    tick(); cycle = setInterval(tick, 4200);
  }, { threshold: .4 }).observe(stage);
}

/* ---------- evidence sheet ---------- */
function evidence(run, typed) {
  const finds = $("#finds"), plot = $("#plot");
  if (!run) {
    $("#tally").innerHTML = "";
    finds.innerHTML = `<li class="empty-state"><b>That idea hasn’t been surveyed on this page.</b><span>Ask your agent to validate it, or run it from a terminal:</span><code>uvx --from ${REPO} demandscout validate "${esc(typed)}"</code></li>`;
    drawMap(plot, null, { W: 800, H: 900, region: { x: 0, y: 0, w: 1, h: 1, cols: 1 }, seed: 3, step: 10 });
    $("#rivals").innerHTML = ""; $("#complaints").innerHTML = "";
    return;
  }
  const c = run.counts;
  $("#tally").innerHTML = [[c["Pain points"], "pain points"], [c["Competitors"], "competitors"], [c["Complaints about competitors"], "complaints about them"], [c["Launches"], "launches"], [answered(run), "sources answered"]]
    .map(([n, l]) => `<div><dt data-n="${n}">${n}</dt><dd>${l}</dd></div>`).join("");
  finds.innerHTML = run.pain.slice(0, 8).map((p, i) => `<li class="find" data-i="${i}">
    <span class="num">${i + 1}</span>
    <a href="${esc(p.url)}" rel="noopener">${esc(p.title)}</a>
    ${p.snippet ? `<blockquote>${esc(clean(p.snippet))}</blockquote>` : ""}
    <div class="meta"><span class="tag ${esc(p.tag)}">#${esc(p.tag || "post")}</span><span>${esc(NAMES[p.source] || p.source)}</span>${p.date ? `<span>${fmtDate(p.date)}</span>` : ""}${p.votes ? `<span>${p.votes} votes</span>` : ""}${p.comments ? `<span>${p.comments} comments</span>` : ""}</div>
  </li>`).join("");
  const marks = drawMap(plot, run, { W: 800, H: 900, region: { x: 130, y: 110, w: 520, h: 690, cols: 2 }, labels: false, seed: 7, step: 10, k: 1.9 });
  const leader = document.createElementNS(NS, "path"); leader.id = "leader"; plot.append(leader);
  plot._marks = marks;
  $("#rivals").innerHTML = run.competitors.map((p) => `<li><a href="${esc(p.url)}" rel="noopener">${esc(p.title)}</a>${p.snippet ? `<p>${esc(p.snippet)}</p>` : ""}<div class="meta"><span>${esc(NAMES[p.source] || p.source)}</span>${p.stars ? `<span>${p.stars} stars</span>` : ""}${p.rating ? `<span>${p.rating}★</span>` : ""}${p.price ? `<span>${esc(p.price)}</span>` : ""}${p.date ? `<span>${fmtDate(p.date)}</span>` : ""}</div></li>`).join("");
  $("#complaints").innerHTML = run.complaints.length
    ? run.complaints.map((p) => `<li><a href="${esc(p.url)}" rel="noopener">${esc(p.title)}</a>${p.snippet ? `<p>${esc(clean(p.snippet))}</p>` : ""}<div class="meta"><span>${esc(NAMES[p.source] || p.source)}</span>${p.date ? `<span>${fmtDate(p.date)}</span>` : ""}</div></li>`).join("")
    : `<li><p>None found for this idea.</p></li>`;
  watchFinds();
  focusFind(0);
}
function focusFind(i) {
  $$(".find").forEach((f) => f.toggleAttribute("data-on", +f.dataset.i === i));
  const plot = $("#plot"), marks = plot._marks || [];
  marks.forEach(({ m }, k) => m.classList.toggle("on", k === i));
  const leader = $("#leader"), mk = marks[i];
  if (leader && mk) { leader.setAttribute("d", `M0 ${mk.y} H${mk.x - 14}`); leader.classList.add("on"); }
}
let findObs;
function watchFinds() {
  findObs?.disconnect();
  findObs = new IntersectionObserver((es) => es.forEach((e) => e.isIntersecting && focusFind(+e.target.dataset.i)), { rootMargin: "-45% 0px -45% 0px" });
  $$(".find").forEach((f) => { findObs.observe(f); f.addEventListener("mouseenter", () => focusFind(+f.dataset.i)); });
}

/* ---------- bento ---------- */
function bento(run) {
  const r = run || RUNS[0], c = r.counts;
  $("#b-counts").innerHTML = [[c["Pain points"], "pain points"], [c["Competitors"], "competitors"], [c["Complaints about competitors"], "complaints about them"], [answered(r), "sources answered"]]
    .map(([n, l]) => `<div><dt data-n="${n}">${n}</dt><dd>${l}</dd></div>`).join("");
  const count = Object.fromEntries(TAGS.map((t) => [t, r.pain.filter((p) => p.tag === t).length]));
  $("#b-tags").innerHTML = TAGS.map((t) => `<li class="${count[t] ? "hot" : ""}">#${t}${count[t] ? ` · ${count[t]}` : ""}</li>`).join("");
  $("#b-comp").innerHTML = r.competitors.slice(0, 4).map((p) => `<li><span>${esc(p.title)}</span><span>${p.stars ? `${p.stars}★` : p.rating ? `${p.rating}★` : esc(NAMES[p.source] || p.source)}</span></li>`).join("");
  $("#b-dots").innerHTML = SOURCES.map((s, i) => {
    const st = r.statuses.find((x) => x.id === s.id)?.status || "needs_setup";
    return `<i class="${st === "ok" ? "ok" : st === "empty" ? "empty" : ""}" style="--i:${i}" title="${esc(LANE[s.id] || s.name)}: ${st.replace("_", " ")}"></i>`;
  }).join("");
}

/* ---------- stations ---------- */
function stations() {
  const li = (s) => `<li>${glyph(s.id)}${esc(LANE[s.id] || s.name)}</li>`;
  $("#ready").innerHTML = SOURCES.filter((s) => !s.setup).map(li).join("");
  $("#setup").innerHTML = SOURCES.filter((s) => s.setup).map(li).join("");
}

/* ---------- install ---------- */
const UVX = `uvx --from ${REPO} demandscout`;
const JSONCFG = (key = "mcpServers", extra = "") => `{\n  "${key}": {\n    "demandscout": {${extra}\n      "command": "uvx",\n      "args": ["--from", "${REPO}", "demandscout"]\n    }\n  }\n}`;
const CLIENTS = [
  { id: "claude", name: "Claude Code", code: `claude mcp add --scope user demandscout -- ${UVX}`, note: "Restart Claude Code, then ask it to validate an idea." },
  { id: "codex", name: "Codex", code: `codex mcp add demandscout -- ${UVX}`, note: "Or add it under [mcp_servers.demandscout] in ~/.codex/config.toml." },
  { id: "cursor", name: "Cursor", code: JSONCFG(), note: "Add to ~/.cursor/mcp.json for every project, or .cursor/mcp.json for one." },
  { id: "github-copilot", name: "VS Code", code: JSONCFG("servers", `\n      "type": "stdio",`), note: "Add to .vscode/mcp.json in your workspace. Note the servers key." },
  { id: "gemini", name: "Gemini CLI", code: JSONCFG(), note: "Add to ~/.gemini/settings.json." },
  { id: "claude", name: "Claude Desktop", code: JSONCFG(), note: "Settings → Developer → Edit Config. If Claude says spawn uvx ENOENT, use the full path from `which uvx` as the command." },
  { id: "zed", name: "Zed", code: JSONCFG("context_servers"), note: "Add to Zed’s settings.json." },
];
function clients() {
  const bar = $("#clients");
  bar.innerHTML = CLIENTS.map((c, i) => `<button class="client" type="button" role="tab" id="tab-${i}" aria-controls="client-panel" aria-selected="${i === 0}" tabindex="${i === 0 ? 0 : -1}" data-i="${i}">${c.id !== "codex" ? `<svg aria-hidden="true"><use href="assets/icons.svg#i-${c.id}"/></svg>` : ""}${c.name}</button>`).join("");
  const pick = (i, focus) => {
    $$(".client", bar).forEach((b, k) => { b.setAttribute("aria-selected", k === i); b.tabIndex = k === i ? 0 : -1; });
    $("#client-code").textContent = CLIENTS[i].code;
    $("#client-note").textContent = CLIENTS[i].note;
    $("#client-panel").setAttribute("aria-labelledby", `tab-${i}`);
    if (focus) bar.children[i].focus();
  };
  bar.addEventListener("click", (e) => { const b = e.target.closest(".client"); if (b) pick(+b.dataset.i); });
  bar.addEventListener("keydown", (e) => {
    const i = +document.activeElement.dataset.i; if (Number.isNaN(i)) return;
    const n = CLIENTS.length, k = { ArrowRight: (i + 1) % n, ArrowLeft: (i - 1 + n) % n, Home: 0, End: n - 1 }[e.key];
    if (k !== undefined) { e.preventDefault(); pick(k, true); }
  });
  pick(0);
}

/* ---------- prompts carry the idea ---------- */
function prompts(idea) {
  const I = idea || "[your idea]";
  const list = [
    ["Validate an idea", `Validate this idea with DemandScout: ${I}. Target customer: [who].\nRun validate_idea, then use read on the 2 most relevant X, Reddit or Hacker News threads.\nScore it with the validate-idea rubric (demand 0–3, willingness to pay 0–3, competition gap 0–2, build effort 0–2) and cite a link for every score.\nGive me a go / pivot / drop verdict and the one change that would most improve it.`, true],
    ["Find an idea", `Use DemandScout to find 10 product ideas a solo developer could build in [area].\nKeep only ideas backed by real posts where people ask for a tool, complain, or say they'd pay (use pain_points and trending).\nFor each: a one-line pitch, the 2–3 strongest links, competitors with prices, and a validate-idea rubric score out of 10.`],
    ["Tear down the competition", `Use DemandScout's competitors and pain_points tools on ${I}.\nMake a table: product, price, rating, what users praise, what they complain about, with links.\nThen list the 3 gaps none of them cover.`],
    ["Get your first 100 users", `Use DemandScout's find_users for ${I}, aimed at [audience].\nGive me a two-week launch plan: which communities, in what order, each one's self-promotion rule, and a draft post for the top 3.`],
    ["Weekly brief", `Give me this week's brief on [niche] using DemandScout: trending (window "week"), launches (search, sources producthunt and hackernews), the loudest complaints and wishes (pain_points), and 3 opportunities. Under 300 words, every point linked.`],
    ["Mine one thread", `Use DemandScout's read tool on [X, Reddit or Hacker News link] and pull out every request, complaint and price people mention, quoting each one with its link.`],
  ];
  $("#prompt-list").innerHTML = list.map(([t, p, wide], i) => `<li class="prompt${wide ? " wide" : ""}"><h3>${t}</h3><p id="pr-${i}">${esc(p)}</p><button class="copy" data-copy="#pr-${i}" type="button">Copy prompt</button></li>`).join("");
}

/* ---------- copy ---------- */
document.addEventListener("click", async (e) => {
  const b = e.target.closest("[data-copy]"); if (!b) return;
  const text = $(b.dataset.copy).textContent;
  try { await navigator.clipboard.writeText(text); }
  catch { const r = document.createRange(); r.selectNodeContents($(b.dataset.copy)); const s = getSelection(); s.removeAllRanges(); s.addRange(r); document.execCommand("copy"); s.removeAllRanges(); }
  const was = b.textContent; b.textContent = "Copied"; b.setAttribute("data-done", "");
  setTimeout(() => { b.textContent = was; b.removeAttribute("data-done"); }, 1600);
});

/* ---------- reveal and count-up ---------- */
function countUp(root) {
  $$("dt[data-n]", root).forEach((dt) => {
    const n = +dt.dataset.n; if (reduce || !n) { dt.textContent = n; return; }
    const t0 = performance.now();
    const f = (now) => { const p = clamp((now - t0) / 900); dt.textContent = Math.round(n * (1 - Math.pow(1 - p, 3))); if (p < 1) requestAnimationFrame(f); };
    requestAnimationFrame(f);
  });
}
const revObs = new IntersectionObserver((es) => es.forEach((e) => {
  if (!e.isIntersecting) return;
  e.target.classList.add("in"); countUp(e.target); revObs.unobserve(e.target);
}), { rootMargin: "0px 0px -10% 0px" });
function watchReveal() {
  const groups = [".strip-h", ".sheet-head", ".tally", ".legend", ".rivals > *", "#tools h2", ".b", ".film h2", ".film-frame", ".install-card", "#prompts h2", ".prompt", "#fair-h", ".fair-grid p", ".stations > div", ".close h2"];
  groups.forEach((g) => $$(g).forEach((el, i) => { el.classList.add("reveal"); el.style.setProperty("--d", i % 6); }));
  if (reduce) { $$(".reveal").forEach((el) => el.classList.add("in")); return; }
  $$(".reveal:not(.in)").forEach((el) => revObs.observe(el));
}

/* ---------- idea field ---------- */
const idea = $("#idea");
const ideaText = () => idea.textContent.replace(/\s+/g, " ").trim();
function setIdea(text, initial) {
  const run = findRun(text);
  const changed = run !== current || initial;
  if (run) current = run;
  if (changed && run) { heroMap(run); lanes(run); stageMap(run); bento(run); }
  windowRun(run, text);
  evidence(run, text);
  prompts(text);
  $$(".samples button").forEach((b) => b.setAttribute("aria-pressed", run ? norm(b.dataset.idea) === norm(run.idea) || (run === RUNS[0] && b === $(".samples button")) : false));
  $("#hint").textContent = run ? "" : "This idea isn’t recorded here. Install DemandScout and ask your agent to validate it.";
  if (!initial) { watchReveal(); countUp($("#window")); }
}
let typing;
idea.addEventListener("input", () => { clearTimeout(typing); typing = setTimeout(() => setIdea(ideaText()), 300); });
idea.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); idea.blur(); } });
idea.addEventListener("paste", (e) => { e.preventDefault(); document.execCommand("insertText", false, e.clipboardData.getData("text/plain").replace(/\s+/g, " ")); });
$$(".samples button").forEach((b) => b.addEventListener("click", () => { idea.textContent = b.dataset.idea === RUNS[0].idea ? "a tool that turns flaky CI failures into GitHub issues" : b.dataset.idea; setIdea(ideaText()); }));

/* ---------- init ---------- */
marquee();
stations();
clients();
setIdea(ideaText(), true);
setStep(0);
watchReveal();
howCycle();
tilt(); howScroll(); stripScroll();
const hero = $(".hero");
hero.addEventListener("pointermove", (e) => { const r = hero.getBoundingClientRect(); hero.style.setProperty("--mx", `${e.clientX - r.left}px`); hero.style.setProperty("--my", `${e.clientY - r.top}px`); $(".hero-light").style.setProperty("--mx", `${e.clientX - r.left}px`); $(".hero-light").style.setProperty("--my", `${e.clientY - r.top}px`); });
let ticking = false;
addEventListener("scroll", () => { if (ticking) return; ticking = true; requestAnimationFrame(() => { tilt(); howScroll(); stripScroll(); ticking = false; }); }, { passive: true });
let rs; addEventListener("resize", () => { clearTimeout(rs); rs = setTimeout(() => { heroMap(current); stageMap(current); howScroll(); }, 200); });
if (OG) { setStep(2); }
