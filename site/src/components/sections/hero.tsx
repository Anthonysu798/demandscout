import { useEffect, useRef, useState } from "react";
import { ArrowUpRight, Menu, X } from "lucide-react";
import type { Run } from "@/data/runs";
import { gsap, useGSAP, MOTION_OK } from "@/lib/gsap";
import { GITHUB, QUICK, RUNS, SAMPLES, SOURCES, VERSION, norm } from "@/lib/site";
import { Button } from "@/components/ui/button";
import { CopyButton } from "@/components/ui/copy-button";
import { Glyph, Mark } from "@/components/ui/glyph";
import { ContourMap, BLANK } from "@/components/contour-map";
import { LiveRun } from "@/components/live-run";
import { cn } from "@/lib/utils";

const LINKS = [["How it works", "#how"], ["Evidence", "#evidence"], ["Tools", "#tools"], ["Install", "#install"], ["FAQ", "#faq"]];

/** One word of the headline, risen from behind its own baseline. */
const W = ({ children }: { children: string }) => (
  <span className="inline-block [clip-path:inset(-0.3em_-0.2em_-0.16em_-0.2em)]"><span data-w className="inline-block">{children}</span></span>
);

export function Nav() {
  const prog = useRef<HTMLDivElement>(null);
  useGSAP(() => {
    const mm = gsap.matchMedia();
    mm.add(MOTION_OK, () => {
      gsap.fromTo(prog.current, { scaleX: 0 }, { scaleX: 1, ease: "none", scrollTrigger: { trigger: document.documentElement, start: "top top", end: "bottom bottom", scrub: 0.3 } });
    });
    return () => mm.revert();
  });
  const [scrolled, setScrolled] = useState(false);
  const [open, setOpen] = useState(false);
  useEffect(() => {
    const on = () => setScrolled(scrollY > 8);
    on(); addEventListener("scroll", on, { passive: true });
    return () => removeEventListener("scroll", on);
  }, []);
  return (
    <header className={cn("fixed inset-x-0 top-0 z-50 transition-[background-color,box-shadow] duration-300", scrolled || open ? "bg-paper/85 shadow-[0_1px_0_var(--color-line)] backdrop-blur-md" : "bg-transparent")}>
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-3 focus:rounded-lg focus:bg-ink focus:px-3 focus:py-2 focus:text-white">Skip to content</a>
      <div ref={prog} aria-hidden="true" className={cn("absolute inset-x-0 bottom-0 h-[2px] origin-left scale-x-0 bg-ink transition-opacity duration-300", scrolled ? "opacity-100" : "opacity-0")} />
      <nav className="mx-auto flex h-16 max-w-[1200px] items-center gap-6 px-5 sm:px-8" aria-label="Main">
        <a href="#top" className="flex items-center gap-2 text-[17px] font-bold tracking-[-0.03em]">
          <Mark className="size-[22px] text-signal" /> DemandScout
        </a>
        <ul className="ml-4 hidden items-center gap-1 md:flex">
          {LINKS.map(([t, h]) => (
            <li key={h}><a href={h} className="rounded-[8px] px-3 py-2 text-[14px] text-ink-2 transition-colors hover:bg-sunk hover:text-ink">{t}</a></li>
          ))}
        </ul>
        <div className="ml-auto flex items-center gap-2">
          <Button asChild size="sm" variant="primary">
            <a href={GITHUB}><Glyph id="github" className="size-3.5 text-white" /> <span className="hidden sm:inline">Star on GitHub</span><span className="sm:hidden">GitHub</span></a>
          </Button>
          <Button size="icon" variant="ghost" className="md:hidden" aria-expanded={open} aria-controls="mobile-menu" aria-label={open ? "Close menu" : "Open menu"} onClick={() => setOpen((v) => !v)}>
            {open ? <X /> : <Menu />}
          </Button>
        </div>
      </nav>
      {open && (
        <ul id="mobile-menu" className="mx-auto grid max-w-[1200px] gap-1 px-5 pb-4 md:hidden">
          {LINKS.map(([t, h]) => (
            <li key={h}><a href={h} onClick={() => setOpen(false)} className="block rounded-[10px] px-3 py-3 text-[16px] font-bold hover:bg-sunk">{t}</a></li>
          ))}
        </ul>
      )}
    </header>
  );
}

export function Hero({ idea, run, onIdea }: { idea: string; run: Run | null; onIdea: (text: string) => void }) {
  const root = useRef<HTMLElement>(null);
  const field = useRef<HTMLSpanElement>(null);
  const timer = useRef<number>(0);
  const [initial] = useState(idea);

  // Text in the field is owned by the DOM while the visitor types; React only writes it for the sample buttons.
  const pick = (text: string) => { if (field.current) field.current.textContent = text; onIdea(text); };

  useGSAP(() => {
    const mm = gsap.matchMedia();
    mm.add(MOTION_OK, () => {
      gsap.from("[data-w]", { yPercent: 115, duration: 1.15, stagger: 0.08, ease: "expo.out", delay: 0.05 });
      gsap.from("[data-field]", { opacity: 0, filter: "blur(14px)", duration: 1.1, ease: "power3.out", delay: 0.2, clearProps: "filter" });
      gsap.from("[data-rise]", { y: 18, autoAlpha: 0, duration: 0.9, stagger: 0.08, ease: "power3.out", delay: 0.25 });
      gsap.fromTo("[data-mark]", { backgroundSize: "0% 100%" }, { backgroundSize: "100% 100%", duration: 1.1, delay: 0.45, ease: "power2.inOut" });
      gsap.fromTo("[data-window]", { rotateX: 16, scale: 0.94, y: 40 }, {
        rotateX: 0, scale: 1, y: 0, ease: "none",
        scrollTrigger: { trigger: "[data-window]", start: "top 98%", end: "top 30%", scrub: 0.6 },
      });
    });
    return () => mm.revert();
  }, { scope: root });

  return (
    <section ref={root} id="top" className="relative overflow-hidden pb-10 pt-28 sm:pt-36">
      <div className="pointer-events-none absolute inset-x-0 top-0 h-[880px] opacity-70 [mask-image:radial-gradient(ellipse_80%_70%_at_70%_20%,#000_30%,transparent_75%)]" aria-hidden="true">
        <ContourMap run={RUNS[0]} opts={{ W: 1600, H: 900, region: { x: 760, y: 120, w: 700, h: 560, cols: 3 }, seed: 23, step: 14, bands: BLANK }} draw className="size-full [&_.bm]:hidden" />
      </div>

      <div className="relative mx-auto max-w-[1200px] px-5 sm:px-8">
        <a data-rise href={`${GITHUB}/releases`} className="group inline-flex items-center gap-2 rounded-full bg-card py-1 pl-1 pr-3 text-[13px] text-ink-2 shadow-card transition-colors hover:text-ink">
          <span className="rounded-full bg-ink px-2 py-0.5 font-mono text-[11px] text-white">v{VERSION}</span>
          Open-source MCP server · MIT · {SOURCES.length} sources
          <ArrowUpRight className="size-3.5 transition-transform duration-200 group-hover:-translate-y-0.5 group-hover:translate-x-0.5" aria-hidden="true" />
        </a>

        <h1 id="ask" className="display mt-7 max-w-[1040px] text-[clamp(42px,7.2vw,96px)]">
          <W>Is</W>{" "}
          <span
            ref={field}
            data-mark
            data-field
            contentEditable="plaintext-only"
            suppressContentEditableWarning
            role="textbox"
            aria-label="Your idea. Type to change it."
            spellCheck={false}
            className="cursor-text rounded-[6px] bg-[linear-gradient(transparent_62%,#ffd9cd_62%,#ffd9cd_92%,transparent_92%)] bg-no-repeat text-ink outline-none [box-decoration-break:clone] focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-sky"
            onInput={(e) => { const t = e.currentTarget.textContent ?? ""; clearTimeout(timer.current); timer.current = window.setTimeout(() => onIdea(t.replace(/\s+/g, " ").trim()), 280); }}
            onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); e.currentTarget.blur(); } }}
            onPaste={(e) => { e.preventDefault(); document.execCommand("insertText", false, e.clipboardData.getData("text/plain").replace(/\s+/g, " ")); }}
          >{initial}</span>{" "}
          <span className="text-ink-3"><W>worth</W> <W>building?</W></span>
        </h1>

        <p data-rise className="mt-7 max-w-[58ch] text-[18px] leading-[1.6] text-ink-2 sm:text-[19px]">
          DemandScout lets your AI agent check before you build. It asks Hacker News, GitHub, Reddit, X, Product Hunt, the App Store and 25 more at once, and answers with what people actually posted, each with a link and a date.
        </p>

        <div data-rise className="mt-9 flex flex-col gap-3 sm:flex-row sm:items-center">
          <div className="flex min-w-0 items-center gap-3 rounded-[14px] bg-ink py-2 pl-4 pr-2 shadow-btn sm:max-w-[520px]">
            <span className="font-mono text-[13px] text-signal" aria-hidden="true">$</span>
            <code className="min-w-0 flex-1 truncate text-[13px] text-white/90">{QUICK}</code>
            <CopyButton text={QUICK} tone="dark" label="Copy" />
          </div>
          <Button asChild variant="secondary" size="lg" className="h-[52px]">
            <a href="#install">Other clients</a>
          </Button>
        </div>

        <div data-rise className="mt-6 flex flex-wrap items-center gap-2 text-[13px] text-ink-3">
          <span className="mr-1">Recorded runs</span>
          {SAMPLES.map((s) => {
            const on = run ? norm(run.idea) === norm(s.idea) || (s === SAMPLES[0] && run.key === "ci") : false;
            return (
              <button key={s.label} type="button" aria-pressed={on} onClick={() => pick(s.idea)}
                className={cn("h-8 rounded-full px-3 font-bold transition-[background-color,color,box-shadow] duration-200 active:scale-95",
                  on ? "bg-ink text-white" : "bg-card text-ink-2 shadow-card hover:text-ink")}>
                {s.label}
              </button>
            );
          })}
          <span className="ml-1">or click the idea above and type your own</span>
        </div>

        <div className="mt-14 [perspective:1600px] sm:mt-20">
          <div data-window className="origin-[50%_0%] will-change-transform">
            <LiveRun run={run} idea={idea} />
          </div>
        </div>
      </div>
    </section>
  );
}
