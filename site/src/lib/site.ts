import { RUNS, SOURCES, type Run, type Post } from "@/data/runs";
import { LANE, NAMES } from "@/lib/terrain";

export const GITHUB = "https://github.com/Anthonysu798/demandscout";
export const REPO = "git+https://github.com/Anthonysu798/demandscout";
export const UVX = `uvx --from ${REPO} demandscout`;
export const QUICK = `claude mcp add demandscout -- ${UVX}`;
export const VERSION = "0.3.2";
export const DEFAULT_IDEA = "a tool that turns flaky CI failures into GitHub issues";

export const OG = typeof location !== "undefined" && new URLSearchParams(location.search).has("og");
export const reducedMotion = () => OG || matchMedia("(prefers-reduced-motion: reduce)").matches;

export const norm = (s: string) => s.trim().toLowerCase().replace(/\s+/g, " ");
export function findRun(text: string): Run | null {
  if (norm(text) === norm(DEFAULT_IDEA)) return RUNS[0];
  return RUNS.find((r) => norm(r.idea) === norm(text)) ?? null;
}
export const SAMPLES = [
  { label: "Flaky CI tests", idea: DEFAULT_IDEA },
  { label: "Invoicing for designers", idea: RUNS[1].idea },
  { label: "ADHD habit tracker", idea: RUNS[2].idea },
];

const GLYPHS: Record<string, string> = { reddit_archive: "reddit", reddit_web: "reddit", x_md: "x", x_web: "x" };
const HAS = new Set(["hackernews", "github", "producthunt", "appstore", "huggingface", "stackexchange", "mastodon", "bluesky", "reddit", "x", "indiehackers", "googleplay", "chromestore", "devto", "medium", "npm", "pypi", "wordpress", "replicate", "arxiv", "semanticscholar", "juejin", "v2ex", "claude", "cursor", "gemini", "github-copilot", "zed", "mcp"]);
export const glyphId = (id: string) => { const g = GLYPHS[id] ?? id; return HAS.has(g) ? g : null; };
export const sourceName = (id: string) => NAMES[id] ?? id;
export const laneName = (id: string) => LANE[id] ?? id;

export const fmtDate = (d?: string) => (d ? new Date(d + "T00:00:00Z").toLocaleDateString("en", { month: "short", year: "numeric", timeZone: "UTC" }) : "");
export const fmtSec = (ms: number) => `${(ms / 1000).toFixed(1)} s`;
export const answered = (run: Run) => run.statuses.filter((s) => s.status === "ok").length;
export const asked = (run: Run) => run.statuses.filter((s) => s.status !== "needs_setup");
export const host = (url: string) => { try { return new URL(url).hostname.replace(/^www\./, ""); } catch { return url; } };
export const cleanTitle = (p: Post) => p.title.replace(/\s*\.\.\.$/, "…");

export const TAGS: { tag: string; means: string }[] = [
  { tag: "wish", means: "Someone wishes it existed" },
  { tag: "looking_for", means: "Someone asks for a tool" },
  { tag: "would_pay", means: "Someone says they’d pay" },
  { tag: "alternative_to", means: "Someone wants out of a product" },
  { tag: "complaint", means: "Someone is fed up" },
  { tag: "low_review", means: "A one- or two-star review" },
];

export const READY = SOURCES.filter((s) => !s.setup);
export const NEEDS_SETUP = SOURCES.filter((s) => s.setup);
export { RUNS, SOURCES };

const JSONCFG = (key = "mcpServers", extra = "") =>
  `{\n  "${key}": {\n    "demandscout": {${extra}\n      "command": "uvx",\n      "args": ["--from", "${REPO}", "demandscout"]\n    }\n  }\n}`;
export const CLIENTS = [
  { id: "claude", name: "Claude Code", code: `claude mcp add --scope user demandscout -- ${UVX}`, note: "Restart Claude Code, then ask it to validate an idea." },
  { id: "codex", name: "Codex", code: `codex mcp add demandscout -- ${UVX}`, note: "Or add it under [mcp_servers.demandscout] in ~/.codex/config.toml." },
  { id: "cursor", name: "Cursor", code: JSONCFG(), note: "Add to ~/.cursor/mcp.json for every project, or .cursor/mcp.json for one." },
  { id: "github-copilot", name: "VS Code", code: JSONCFG("servers", `\n      "type": "stdio",`), note: "Add to .vscode/mcp.json in your workspace. Note the servers key." },
  { id: "gemini", name: "Gemini CLI", code: JSONCFG(), note: "Add to ~/.gemini/settings.json." },
  { id: "claude", name: "Claude Desktop", code: JSONCFG(), note: "Settings → Developer → Edit Config. If Claude says spawn uvx ENOENT, use the full path from `which uvx` as the command." },
  { id: "zed", name: "Zed", code: JSONCFG("context_servers"), note: "Add to Zed’s settings.json." },
];

export const AGENT_INSTALL = `Install the DemandScout MCP server (${GITHUB}) for me and check that it works.
1. Check that uv is installed (uv --version). If not, install it from https://docs.astral.sh/uv/.
2. Register it as an MCP server in this client. Server command: ${UVX}
3. Run: ${UVX} sources --check
   Show me which sources are ready and which free keys would unlock the rest.
4. Tell me whether I need to restart the client before the tools appear.`;

export function prompts(idea: string) {
  const I = idea || "[your idea]";
  return [
    { title: "Validate an idea", wide: true, text: `Validate this idea with DemandScout: ${I}. Target customer: [who].\nRun validate_idea, then use read on the 2 most relevant X, Reddit or Hacker News threads.\nScore it with the validate-idea rubric (demand 0–3, willingness to pay 0–3, competition gap 0–2, build effort 0–2) and cite a link for every score.\nGive me a go / pivot / drop verdict and the one change that would most improve it.` },
    { title: "Find an idea", text: `Use DemandScout to find 10 product ideas a solo developer could build in [area].\nKeep only ideas backed by real posts where people ask for a tool, complain, or say they'd pay (use pain_points and trending).\nFor each: a one-line pitch, the 2–3 strongest links, competitors with prices, and a validate-idea rubric score out of 10.` },
    { title: "Tear down the competition", text: `Use DemandScout's competitors and pain_points tools on ${I}.\nMake a table: product, price, rating, what users praise, what they complain about, with links.\nThen list the 3 gaps none of them cover.` },
    { title: "Get your first 100 users", text: `Use DemandScout's find_users for ${I}, aimed at [audience].\nGive me a two-week launch plan: which communities, in what order, each one's self-promotion rule, and a draft post for the top 3.` },
    { title: "Weekly brief", text: `Give me this week's brief on [niche] using DemandScout: trending (window "week"), launches (search, sources producthunt and hackernews), the loudest complaints and wishes (pain_points), and 3 opportunities. Under 300 words, every point linked.` },
    { title: "Mine one thread", text: `Use DemandScout's read tool on [X, Reddit or Hacker News link] and pull out every request, complaint and price people mention, quoting each one with its link.` },
  ];
}

export const FAQ = [
  { q: "Is it free?", a: "Yes. DemandScout is MIT-licensed and runs on your machine. It needs no keys. The optional keys are free, except X’s official API, which is pay-per-use and capped." },
  { q: "Why not just ask ChatGPT or Claude?", a: "A model on its own answers from training data that is months old, and it can’t show you the thread where someone said “I’d pay for this”. DemandScout fetches live posts, reviews and launches, and makes every claim link to its source, so you can check it." },
  { q: "Does it scrape or get around blocks?", a: "No. It uses official APIs and feeds, reads public pages only where robots.txt allows, and reaches sites that block bots only through a search engine’s results." },
  { q: "Where does my data go?", a: "Nowhere but the sources it queries. Your keys stay in your environment or config file. The cache is on your disk. There’s no account and no telemetry." },
  { q: "Some sources say needs_setup or rate_limited. Is it broken?", a: "No. Every result lists which sources answered. needs_setup names the free key or setup that turns the source on. rate_limited and timeout mean the source was busy, and other sources still answered." },
];
