import { useEffect, useRef, useState } from "react";
import { ArrowUpRight, MessageSquare, ThumbsUp } from "lucide-react";
import type { Run } from "@/data/runs";
import { gsap, ScrollTrigger, useGSAP, MOTION_OK } from "@/lib/gsap";
import { answered, cleanTitle, fmtDate, host, sourceName, TAGS } from "@/lib/site";
import { ContourMap } from "@/components/contour-map";
import { Glyph } from "@/components/ui/glyph";
import { Head, Section } from "@/components/section";
import { cn } from "@/lib/utils";

const TALLY = [["Pain points", "pain points"], ["Competitors", "competitors"], ["Complaints about competitors", "complaints about them"], ["Launches", "past launches"]] as const;

function Count({ n }: { n: number }) {
  const ref = useRef<HTMLElement>(null);
  useGSAP(() => {
    const mm = gsap.matchMedia();
    mm.add(MOTION_OK, () => {
      const o = { v: 0 };
      gsap.to(o, { v: n, duration: 1.1, ease: "power2.out", scrollTrigger: { trigger: ref.current, start: "top 90%", once: true }, onUpdate: () => { if (ref.current) ref.current.textContent = String(Math.round(o.v)); } });
    });
    return () => mm.revert();
  }, { dependencies: [n] });
  return <dt ref={ref} className="tnum text-[clamp(40px,5vw,64px)] font-bold leading-none tracking-[-0.04em]">{n}</dt>;
}

export function Evidence({ run }: { run: Run }) {
  const [active, setActive] = useState(-1);
  const list = useRef<HTMLOListElement>(null);
  const cam = useRef<HTMLDivElement>(null);
  const pts = useRef<{ x: number; y: number }[]>([]);

  // The map's camera glides to the benchmark of the post being read.
  useEffect(() => {
    const el = cam.current;
    if (!el || !matchMedia("(min-width: 1024px) and (prefers-reduced-motion: no-preference)").matches) return;
    const box = el.parentElement!;
    const w = box.clientWidth, h = box.clientHeight, pt = pts.current[active];
    if (active < 0 || !pt) { gsap.to(el, { x: 0, y: 0, scale: 1, duration: 0.9, ease: "power3.inOut", overwrite: true }); return; }
    const s = 1.55, px = (pt.x / 800) * w, py = (pt.y / 960) * h;
    const x = gsap.utils.clamp(w - w * s, 0, w / 2 - px * s), y = gsap.utils.clamp(h - h * s, 0, h * 0.46 - py * s);
    gsap.to(el, { x, y, scale: s, duration: 1.1, ease: "power3.inOut", overwrite: true });
  }, [active]);
  const finds = run.pain.slice(0, 8);

  // While reading the list, the post at the middle of the screen lights its benchmark on the map.
  useGSAP(() => {
    const mm = gsap.matchMedia();
    mm.add("(min-width: 1024px)", () => {
      gsap.utils.toArray<HTMLElement>("[data-find]", list.current).forEach((el, i) => {
        ScrollTrigger.create({ trigger: el, start: "top 55%", end: "bottom 45%", onToggle: (s) => { if (s.isActive) setActive(i); } });
      });
    });
    return () => mm.revert();
  }, { dependencies: [run], revertOnUpdate: true });

  return (
    <Section id="evidence" labelledBy="ev-h">
      <Head id="ev-h" align="split" title={<>What comes back</>} lede={<>One <code className="rounded-[5px] bg-sunk px-1 font-mono text-[0.88em]">validate_idea</code> call, recorded on 19 December 2026 for “{run.idea}”. Every line links to the post it came from.</>} />

      <dl className="mt-14 grid grid-cols-2 gap-px overflow-hidden rounded-[20px] bg-line shadow-[0_0_0_1px_var(--color-line)] md:grid-cols-5">
        {TALLY.map(([k, label]) => (
          <div key={k} data-up className="flex flex-col-reverse gap-2 bg-card p-5 sm:p-6"><dd className="text-[14px] text-ink-3">{label}</dd><Count n={run.counts[k]} /></div>
        ))}
        <div data-up className="col-span-2 flex flex-col-reverse gap-2 bg-card p-5 sm:p-6 md:col-span-1"><dd className="text-[14px] text-ink-3">sources answered</dd><Count n={answered(run)} /></div>
      </dl>

      <div className="mt-10 grid gap-10 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)] lg:gap-14">
        <ol ref={list} className="flex flex-col gap-3" onMouseLeave={() => setActive(-1)}>
          {finds.map((p, i) => (
            <li key={p.url} data-find data-up onMouseEnter={() => setActive(i)} onFocus={() => setActive(i)}
              className={cn("rounded-[18px] transition-[background-color,box-shadow] duration-300", active === i ? "bg-card shadow-window" : "bg-transparent")}>
              <a href={p.url} className="group flex gap-4 p-5 outline-none">
                <span className={cn("tnum mt-0.5 grid size-7 shrink-0 place-items-center rounded-full text-[13px] font-bold transition-colors duration-300", active === i ? "bg-signal text-ink" : "bg-sunk text-ink-2")}>{i + 1}</span>
                <span className="min-w-0 flex-1">
                  <span className="flex items-start gap-2 text-[17px] font-bold leading-snug tracking-[-0.015em]">
                    <span className="group-hover:underline group-focus-visible:underline">{cleanTitle(p)}</span>
                    <ArrowUpRight className="mt-1 size-4 shrink-0 text-ink-3 opacity-0 transition-[opacity,transform] duration-200 group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:opacity-100" aria-hidden="true" />
                  </span>
                  {p.snippet && <span className="mt-1.5 line-clamp-2 block text-[14.5px] leading-[1.55] text-ink-2">{p.snippet}</span>}
                  <span className="mt-2.5 flex flex-wrap items-center gap-x-3 gap-y-1 font-mono text-[12px] text-ink-3">
                    <span className="rounded-[5px] bg-signal-soft px-1.5 py-px text-signal-ink">#{p.tag}</span>
                    <span className="inline-flex items-center gap-1.5"><Glyph id={p.source} className="size-3" />{sourceName(p.source)}</span>
                    {p.date && <span>{fmtDate(p.date)}</span>}
                    {p.votes != null && <span className="inline-flex items-center gap-1"><ThumbsUp className="size-3" aria-hidden="true" />{p.votes}</span>}
                    {p.comments != null && <span className="inline-flex items-center gap-1"><MessageSquare className="size-3" aria-hidden="true" />{p.comments}</span>}
                  </span>
                </span>
              </a>
            </li>
          ))}
        </ol>

        <div className="hidden lg:block">
          <div className="sticky top-24">
            <div className="graph relative aspect-[5/6] overflow-hidden rounded-[24px] bg-paper shadow-[inset_0_0_0_1px_var(--color-line)]">
              <div ref={cam} className="absolute inset-0 origin-top-left">
              <ContourMap run={run} active={active} onMarks={(m) => { pts.current = m; }} opts={{ W: 800, H: 960, region: { x: 110, y: 110, w: 520, h: 740, cols: 2 }, labels: true, seed: 5, k: 1.15, step: 10 }} className="absolute inset-0 size-full" label="Map of the eight strongest posts" />
              </div>
            </div>
            <dl className="mt-5 grid grid-cols-2 gap-x-6 gap-y-2 text-[13px]">
              {TAGS.map((t) => (
                <div key={t.tag} className="flex gap-2"><dt className="font-mono text-signal-ink">#{t.tag}</dt><dd className="text-ink-3">{t.means}</dd></div>
              ))}
            </dl>
          </div>
        </div>
      </div>

      <div className="mt-20 grid gap-10 lg:grid-cols-[minmax(0,1.35fr)_minmax(0,1fr)]">
        <div>
          <h3 data-up className="text-[22px] font-bold tracking-[-0.025em]">Who’s already there</h3>
          <ul className="mt-5 divide-y divide-line overflow-hidden rounded-[18px] bg-card shadow-card">
            {run.competitors.slice(0, 5).map((c) => (
              <li key={c.url} data-up>
                <a href={c.url} className="group grid grid-cols-[minmax(0,1fr)_auto] gap-x-4 gap-y-1 p-5 transition-colors hover:bg-paper">
                  <span className="truncate text-[15.5px] font-bold group-hover:underline">{c.title}</span>
                  <span className="inline-flex items-center gap-1.5 font-mono text-[12px] text-ink-3"><Glyph id={c.source} className="size-3" />{sourceName(c.source)}{c.date ? ` · ${fmtDate(c.date)}` : ""}</span>
                  {c.snippet && <span className="col-span-2 line-clamp-1 text-[14px] text-ink-2">{c.snippet}</span>}
                </a>
              </li>
            ))}
          </ul>
        </div>
        <aside>
          <h3 data-up className="text-[22px] font-bold tracking-[-0.025em]">Complaints about them</h3>
          <ul className="mt-5 flex flex-col gap-3">
            {run.complaints.slice(0, 3).map((c) => (
              <li key={c.url} data-up>
                <a href={c.url} className="group block rounded-[18px] bg-card p-5 shadow-card transition-shadow hover:shadow-window">
                  <span className="block text-[15px] font-bold group-hover:underline">{c.title}</span>
                  {c.snippet && <span className="mt-1.5 line-clamp-2 block text-[14px] leading-[1.55] text-ink-2">“{c.snippet}”</span>}
                  <span className="mt-2 block font-mono text-[12px] text-ink-3">{c.tag ? `#${c.tag} · ` : ""}{host(c.url)}</span>
                </a>
              </li>
            ))}
          </ul>
        </aside>
      </div>
    </Section>
  );
}
