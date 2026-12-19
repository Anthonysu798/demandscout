import { useMemo, useRef, useState } from "react";
import { gsap, SplitText, useGSAP, MOTION_OK } from "@/lib/gsap";
import { ArrowUpRight, Play } from "lucide-react";
import { AGENT_INSTALL, CLIENTS, FAQ, GITHUB, NEEDS_SETUP, QUICK, READY, RUNS, laneName, prompts } from "@/lib/site";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion";
import { CopyButton } from "@/components/ui/copy-button";
import { Button } from "@/components/ui/button";
import { Glyph, Mark } from "@/components/ui/glyph";
import { ContourMap, BLANK } from "@/components/contour-map";

const NIGHT_BLANK: typeof BLANK = [[12, 15, 13], [12, 15, 13], [12, 15, 13], [12, 15, 13], [12, 15, 13]];
import { Head, Section } from "@/components/section";
import { cn } from "@/lib/utils";

export function Film() {
  const [playing, setPlaying] = useState(false);
  return (
    <Section id="film" labelledBy="film-h" className="pt-8">
      <Head id="film-h" align="split" title="The whole thing in 38 seconds" lede={<>A real run, start to finish. Prefer the page itself? <a className="underline decoration-line-2 underline-offset-4 hover:decoration-ink" href="./media/walkthrough.mp4">Watch the walkthrough</a>.</>} />
      <div data-up className="relative mt-12 overflow-hidden rounded-[24px] bg-card shadow-window ring-1 ring-line">
        <video className="block aspect-video w-full" src="./media/launch.mp4" poster="./media/launch-poster.jpg" controls={playing} playsInline preload="none" onPlay={() => setPlaying(true)} />
        {!playing && (
          <button type="button" aria-label="Play the 38-second launch film" onClick={(e) => { const v = e.currentTarget.previousElementSibling as HTMLVideoElement; setPlaying(true); v.play(); }}
            className="group absolute inset-0 grid place-items-center bg-ink/[0.04] transition-colors hover:bg-ink/0">
            <span className="flex items-center gap-3 rounded-full bg-card py-2.5 pl-2.5 pr-5 text-[15px] font-bold text-ink shadow-window transition-transform duration-300 ease-out group-hover:scale-[1.04] group-active:scale-[0.98]">
              <span className="grid size-9 place-items-center rounded-full bg-signal"><Play className="size-4 fill-ink" aria-hidden="true" /></span>
              Play the film · 0:38
            </span>
          </button>
        )}
      </div>
    </Section>
  );
}

export function Install() {
  return (
    <Section id="install" labelledBy="install-h">
      <div className="grid gap-12 lg:grid-cols-[minmax(0,0.8fr)_minmax(0,1.2fr)] lg:gap-16">
        <div>
          <Head id="install-h" title="Add it to your agent" lede={<>You need <a className="underline decoration-line-2 underline-offset-4 hover:decoration-ink" href="https://docs.astral.sh/uv/">uv</a>. Pick your client and paste. No account, no keys to start.</>} />
          <details data-up className="group mt-8 rounded-[16px] bg-card shadow-card [&_summary::-webkit-details-marker]:hidden">
            <summary className="flex cursor-pointer list-none items-center justify-between gap-4 p-5 text-[15px] font-bold">
              Or let your agent install it
              <span className="text-ink-3 transition-transform duration-300 group-open:rotate-45" aria-hidden="true">+</span>
            </summary>
            <div className="px-5 pb-5">
              <pre className="whitespace-pre-wrap rounded-[12px] bg-paper p-4 font-mono text-[12.5px] leading-[1.6] text-ink-2 shadow-[inset_0_0_0_1px_var(--color-line)]">{AGENT_INSTALL}</pre>
              <CopyButton className="mt-3" text={AGENT_INSTALL} label="Copy prompt" />
            </div>
          </details>
        </div>
        <Tabs data-up defaultValue="0" className="min-w-0 rounded-[24px] bg-card p-3 shadow-window sm:p-4">
          <TabsList aria-label="Client">
            {CLIENTS.map((c, i) => (
              <TabsTrigger key={c.name} value={String(i)}>{c.id !== "codex" && <Glyph id={c.id} />}{c.name}</TabsTrigger>
            ))}
          </TabsList>
          {CLIENTS.map((c, i) => (
            <TabsContent key={c.name} value={String(i)} className="mt-3 outline-none data-[state=active]:animate-[fade-up_.35s_var(--ease-out)]">
              <div className="relative rounded-[16px] bg-ink p-5 pr-24 text-white">
                <pre className="overflow-x-auto whitespace-pre font-mono text-[13px] leading-[1.7] text-white/90"><code>{c.code}</code></pre>
                <CopyButton className="absolute right-3 top-3" text={c.code} tone="dark" />
              </div>
              <p className="px-2 pb-1 pt-4 text-[14px] text-ink-2">{c.note}</p>
            </TabsContent>
          ))}
        </Tabs>
      </div>
    </Section>
  );
}

export function Prompts({ idea }: { idea: string }) {
  const list = useMemo(() => prompts(idea), [idea]);
  return (
    <Section id="prompts" labelledBy="prompts-h" className="pt-0">
      <Head id="prompts-h" align="split" title="Then ask it like this" lede="Copy-paste prompts. Your idea from the top of the page is already filled in." />
      <ul className="mt-12 grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {list.map((p) => (
          <li key={p.title} data-up className={cn("flex flex-col rounded-[20px] bg-card p-6 shadow-card", p.wide && "md:col-span-2 lg:col-span-3 lg:grid lg:grid-cols-[minmax(0,0.35fr)_minmax(0,1fr)] lg:gap-8")}>
            <div className="flex items-start justify-between gap-4 lg:flex-col lg:justify-start">
              <h3 className="text-[18px] font-bold tracking-[-0.02em]">{p.title}</h3>
              <CopyButton text={p.text} label="Copy" />
            </div>
            <p className="mt-3 whitespace-pre-line font-mono text-[12.5px] leading-[1.65] text-ink-2 lg:mt-0">{p.text}</p>
          </li>
        ))}
      </ul>
    </Section>
  );
}

const FAIR = [
  ["APIs first", <>Official APIs and feeds come first. A public page is read only where its <code className="font-mono text-[0.9em]">robots.txt</code> allows it.</>],
  ["Says who it is", <>Every request carries <code className="break-all font-mono text-[0.9em]">DemandScout/0.3.2 (+github.com/Anthonysu798/demandscout)</code>.</>],
  ["No tricks", <>No fake browsers, proxy rotation, CAPTCHA solving or borrowed logins. Sites that block bots are reached only through a search engine.</>],
  ["Capped spend", <>The one paid source, X’s API, stops at a daily cap you set: $1 by default.</>],
] as const;

export function Fair() {
  return (
    <Section labelledBy="fair-h" className="border-y border-line bg-card">
      <Head id="fair-h" title="It surveys from public paths" />
      <div className="mt-12 grid gap-px overflow-hidden rounded-[20px] bg-line shadow-[0_0_0_1px_var(--color-line)] sm:grid-cols-2 lg:grid-cols-4">
        {FAIR.map(([t, b]) => (
          <div key={t} data-up className="bg-paper p-6"><h3 className="text-[17px] font-bold tracking-[-0.015em]">{t}</h3><p className="mt-2 text-[14.5px] leading-[1.6] text-ink-2">{b}</p></div>
        ))}
      </div>
      <div className="mt-12 grid gap-10 lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
        {[["Ready with no setup", READY], ["Ready with a free key or a search engine", NEEDS_SETUP]].map(([title, list]) => (
          <div key={title as string} data-up>
            <h3 className="text-[14px] font-bold text-ink-2">{title as string}</h3>
            <ul className="mt-4 flex flex-wrap gap-2">
              {(list as typeof READY).map((s) => (
                <li key={s.id} className="inline-flex h-8 items-center gap-2 rounded-[9px] bg-paper px-3 text-[13px] text-ink-2 shadow-[inset_0_0_0_1px_var(--color-line)]"><Glyph id={s.id} className="size-3.5 text-ink" />{laneName(s.id)}</li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </Section>
  );
}

export function Faq() {
  return (
    <Section id="faq" labelledBy="faq-h">
      <div className="grid gap-10 lg:grid-cols-[minmax(0,0.8fr)_minmax(0,1.2fr)] lg:gap-16">
        <div className="lg:sticky lg:top-28 lg:self-start"><Head id="faq-h" title="Questions" lede={<>Anything else is in the <a className="underline decoration-line-2 underline-offset-4 hover:decoration-ink" href={GITHUB + "#readme"}>README</a>.</>} /></div>
        <Accordion data-up type="single" collapsible defaultValue="0" className="border-t border-line">
          {FAQ.map((f, i) => (
            <AccordionItem key={f.q} value={String(i)}><AccordionTrigger>{f.q}</AccordionTrigger><AccordionContent forceMount>{f.a}</AccordionContent></AccordionItem>
          ))}
        </Accordion>
      </div>
    </Section>
  );
}

export function Close() {
  const root = useRef<HTMLElement>(null);
  useGSAP(() => {
    const mm = gsap.matchMedia();
    mm.add(MOTION_OK, () => {
      const side = () => `${Math.max(20, (innerWidth - 1200) / 2)}px`;
      gsap.fromTo("[data-panel]", { clipPath: () => `inset(0px ${side()} 0px ${side()} round 32px)` }, {
        clipPath: "inset(0px 0px 0px 0px round 0px)", ease: "none",
        scrollTrigger: { trigger: root.current, start: "top 92%", end: "top 12%", scrub: 0.4, invalidateOnRefresh: true },
      });
      const split = SplitText.create("#close-h", { type: "lines", mask: "lines", linesClass: "pb-[0.06em] -mb-[0.06em]" });
      gsap.from(split.lines, { yPercent: 105, duration: 1.1, stagger: 0.1, ease: "expo.out", scrollTrigger: { trigger: "#close-h", start: "top 80%", once: true } });
      gsap.from("[data-close-rise]", { y: 18, autoAlpha: 0, duration: 0.9, stagger: 0.1, scrollTrigger: { trigger: "#close-h", start: "top 75%", once: true } });
    });
    return () => mm.revert();
  }, { scope: root });

  return (
    <section ref={root} aria-labelledby="close-h" className="pt-12">
      <div data-panel className="relative overflow-hidden bg-ink px-5 py-28 text-center text-white [clip-path:inset(0px_max(20px,calc((100%-1200px)/2))_0px_max(20px,calc((100%-1200px)/2))_round_32px)] sm:px-12 sm:py-40">
        <div className="pointer-events-none absolute inset-0 [mask-image:radial-gradient(ellipse_75%_85%_at_50%_100%,#000_25%,transparent_80%)]" aria-hidden="true">
          <ContourMap run={RUNS[1]} opts={{ W: 1600, H: 800, region: { x: 300, y: 260, w: 1000, h: 480, cols: 4 }, seed: 19, step: 14, bands: NIGHT_BLANK }} draw className="map-night size-full [&_.bm]:hidden" />
        </div>
        <div className="relative mx-auto max-w-[860px]">
          <Mark className="mx-auto size-10 text-signal" />
          <h2 id="close-h" className="display mt-6 text-[clamp(40px,6.4vw,84px)]">Know before you spend three months building it</h2>
          <p data-close-rise className="mx-auto mt-6 max-w-[52ch] text-[17px] text-white/70">Free and open source. MIT. Runs on your machine. Works with Claude, Codex, Cursor and any MCP client.</p>
          <div data-close-rise className="mx-auto mt-10 flex max-w-[660px] flex-col gap-3 sm:flex-row">
            <div className="flex min-w-0 flex-1 items-center gap-3 rounded-[14px] bg-white/[0.07] py-2 pl-4 pr-2 text-left shadow-[inset_0_0_0_1px_rgb(255_255_255/.14)]">
              <span className="font-mono text-[13px] text-signal" aria-hidden="true">$</span>
              <code className="min-w-0 flex-1 truncate text-[13px] text-white/90">{QUICK}</code>
              <CopyButton text={QUICK} tone="dark" />
            </div>
            <Button asChild variant="secondary" size="lg" className="h-[52px]">
              <a href={GITHUB}><Glyph id="github" className="size-4" /> Read the code <ArrowUpRight className="transition-transform duration-200 group-hover/btn:-translate-y-0.5 group-hover/btn:translate-x-0.5" aria-hidden="true" /></a>
            </Button>
          </div>
        </div>
      </div>
    </section>
  );
}

export function Footer() {
  return (
    <footer className="border-t border-line">
      <div className="mx-auto flex max-w-[1200px] flex-col gap-6 px-5 py-10 text-[13px] text-ink-3 sm:px-8 md:flex-row md:items-start md:justify-between">
        <a href="#top" className="flex items-center gap-2 text-[15px] font-bold tracking-[-0.02em] text-ink"><Mark className="size-5 text-signal" /> DemandScout</a>
        <p className="max-w-[68ch] leading-[1.6]">
          DemandScout started as a fork of <a className="underline underline-offset-2 hover:text-ink" href="https://github.com/Talljack/mcp_server_trending">mcp_server_trending</a> by Talljack. Source glyphs from <a className="underline underline-offset-2 hover:text-ink" href="https://simpleicons.org">Simple Icons</a> (CC0), trademarks of their owners. Bricolage Grotesque and Red Hat Mono under the <a className="underline underline-offset-2 hover:text-ink" href="./assets/fonts/BricolageGrotesque-OFL.txt">SIL Open Font License</a>.
        </p>
      </div>
    </footer>
  );
}

/** 1280×640 social preview, rendered from ?og. */
export function OgCard() {
  return (
    <div className="relative grid h-[640px] w-[1280px] content-center overflow-hidden bg-paper px-[88px]">
      <div className="absolute inset-0 [mask-image:radial-gradient(ellipse_80%_90%_at_85%_30%,#000_25%,transparent_75%)]">
        <ContourMap run={RUNS[0]} opts={{ W: 1280, H: 640, region: { x: 700, y: 90, w: 520, h: 440, cols: 3 }, seed: 23, step: 12, bands: BLANK }} className="size-full [&_.bm]:hidden" />
      </div>
      <div className="relative">
        <p className="flex items-center gap-2.5 text-[26px] font-bold tracking-[-0.03em]"><Mark className="size-8 text-signal" /> DemandScout</p>
        <h1 className="display mt-8 max-w-[1050px] text-[76px]">
          Is <span className="bg-[linear-gradient(transparent_62%,#ffd9cd_62%,#ffd9cd_92%,transparent_92%)] [box-decoration-break:clone]">a tool that turns flaky CI failures into GitHub issues</span> <span className="text-ink-3">worth building?</span>
        </h1>
        <p className="mt-8 max-w-[860px] text-[23px] leading-[1.5] text-ink-2">Your AI agent checks first: real posts, competitors and complaints from 31 sources, each with a link and a date.</p>
        <p className="mt-8 font-mono text-[18px] text-ink-3">github.com/Anthonysu798/demandscout</p>
      </div>
    </div>
  );
}
