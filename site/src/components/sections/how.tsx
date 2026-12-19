import { useRef, useState, type CSSProperties } from "react";
import { LoaderCircle, MessageSquareText, Radar, ListChecks } from "lucide-react";
import type { Run } from "@/data/runs";
import { gsap, useGSAP } from "@/lib/gsap";
import { asked, cleanTitle, fmtSec, glyphId, laneName, sourceName } from "@/lib/site";
import { Glyph, Mark } from "@/components/ui/glyph";
import { ContourMap } from "@/components/contour-map";
import { cn } from "@/lib/utils";

const STEPS = [
  { icon: MessageSquareText, title: "Ask in plain words", body: <>You tell your agent the idea. It calls <code className="rounded-[5px] bg-sunk px-1 font-mono text-[0.9em]">validate_idea</code>: no forms, no dashboards.</> },
  { icon: Radar, title: "Every source at once", body: <>Each source gets six seconds and the whole survey gets eight. Slow ones are dropped, not waited for. These are the real timings of one run.</> },
  { icon: ListChecks, title: "Evidence you can click", body: <>Pain points, competitors, complaints about them and past launches, each with a link and a date, so your agent cites instead of guessing.</> },
];

function Ask({ run }: { run: Run }) {
  return (
    <div className="flex h-full flex-col justify-center gap-4 p-6 sm:p-8">
      <div className="ml-auto max-w-[86%] rounded-[16px] rounded-br-[6px] bg-ink px-4 py-3 text-[15px] leading-[1.5] text-white">
        Is {run.idea} worth building?
      </div>
      <div className="flex max-w-[86%] items-center gap-2.5 rounded-[16px] rounded-bl-[6px] bg-sunk px-4 py-3 text-[14px] text-ink-2">
        <LoaderCircle className="size-4 animate-spin text-moss motion-reduce:animate-none" aria-hidden="true" />
        Calling <code className="font-mono text-[13px] text-moss">validate_idea</code> on {asked(run).length} sources
      </div>
    </div>
  );
}

function Lanes({ run, static: still }: { run: Run; static?: boolean }) {
  const lanes = asked(run).slice().sort((a, b) => a.ms - b.ms).slice(0, 13);
  const slow = Math.max(...asked(run).map((s) => s.ms));
  return (
    <div className="flex h-full flex-col p-5 sm:p-7" style={still ? ({ "--p": 1 } as CSSProperties) : undefined}>
      <div className="mb-3 grid grid-cols-[132px_minmax(0,1fr)] font-mono text-[11px] text-ink-3 sm:grid-cols-[150px_minmax(0,1fr)]">
        <span>source</span>
        <span className="flex justify-between"><span>0 s</span><span>{fmtSec(slow / 2)}</span><span>{fmtSec(slow)}</span></span>
      </div>
      <div className="relative flex flex-col">
        <div aria-hidden="true" className="pointer-events-none absolute inset-y-0 left-[132px] right-0 sm:left-[150px]">
          <div className="absolute inset-y-0 w-px bg-sky" style={{ left: "calc(var(--p, 0) * 100%)" }}>
            <span className="tnum absolute -top-1 right-1.5 whitespace-nowrap rounded-[5px] bg-sky px-1.5 py-0.5 font-mono text-[10px] text-white" data-clock>{fmtSec(slow)}</span>
          </div>
        </div>
        {lanes.map((s) => (
          <div key={s.id} className="grid h-7 grid-cols-[132px_minmax(0,1fr)] items-center text-[12.5px] sm:grid-cols-[150px_minmax(0,1fr)]" style={{ "--t": s.ms / slow } as CSSProperties}>
            <span className="flex min-w-0 items-center gap-2 pr-3 text-ink-2"><Glyph id={s.id} className="size-3" /><span className="truncate">{laneName(s.id)}</span></span>
            <span className="relative h-full">
              <span className="absolute left-0 top-1/2 h-[3px] -translate-y-1/2 origin-left rounded-full bg-line-2" style={{ width: `${(s.ms / slow) * 100}%`, transform: "translateY(-50%) scaleX(clamp(0, calc(var(--p, 0) / var(--t)), 1))" }} />
              <span className="absolute top-1/2 flex -translate-y-1/2 items-center gap-1.5 whitespace-nowrap pl-2 font-mono text-[10.5px]"
                style={{ left: `${(s.ms / slow) * 100}%`, opacity: "clamp(0, calc((var(--p, 0) - var(--t)) * 40 + 1), 1)", ...(s.ms / slow > 0.7 ? { left: "auto", right: `${100 - (s.ms / slow) * 100}%`, paddingLeft: 0, paddingRight: 8, transform: "translateY(-50%)" } : {}) }}>
                <span className={cn("size-2 rounded-full", s.status === "ok" ? "bg-signal" : "border border-ink-3 bg-card")} />
                <span className={s.status === "ok" ? "text-ink" : "text-ink-3"}>{s.status === "ok" ? `${s.count} found` : s.status.replace("_", " ")}</span>
              </span>
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

function Finds({ run }: { run: Run }) {
  return (
    <div className="flex h-full flex-col justify-center gap-3 p-6 sm:p-8">
      {run.pain.slice(0, 3).map((p, i) => (
        <a key={p.url} href={p.url} className="group flex gap-3 rounded-[14px] bg-card p-4 shadow-card transition-shadow hover:shadow-window">
          <span className="tnum grid size-6 shrink-0 place-items-center rounded-full bg-signal text-[12px] font-bold">{i + 1}</span>
          <span className="min-w-0">
            <span className="block truncate text-[15px] font-bold group-hover:underline">{cleanTitle(p)}</span>
            <span className="mt-0.5 block font-mono text-[11.5px] text-ink-3">#{p.tag} · {sourceName(p.source)}</span>
          </span>
        </a>
      ))}
    </div>
  );
}


/* ---------- The survey station (desktop, motion allowed) ----------
   One pulse goes out to every asked source at once. Each answer travels back
   along its sight line and lands at the time it really took in the recorded run.
   Then the station gives way to the terrain and the real posts are pinned on it. */

const C = 400, R = 200, IN = 72, TRAVEL = 950;
const polar = (r: number, deg: number) => { const a = ((deg - 90) * Math.PI) / 180; return [C + r * Math.cos(a), C + r * Math.sin(a)] as const; };
const STATUS_TEXT: Record<string, string> = { empty: "0", rate_limited: "busy", error: "error", timeout: "slow" };

function Station({ run }: { run: Run }) {
  const srcs = asked(run);
  const n = srcs.length;
  return (
    <svg viewBox="0 0 800 800" className="absolute inset-0 size-full overflow-visible" aria-hidden="true">
      <circle cx={C} cy={C} r={R} pathLength={1} strokeDasharray="1" className="fill-none stroke-[rgb(12_15_13/.16)]" data-draw />
      <circle cx={C} cy={C} r={(R + IN) / 2} pathLength={1} strokeDasharray="1" className="fill-none stroke-[rgb(12_15_13/.07)]" data-draw />
      <circle cx={C} cy={C} r={IN} pathLength={1} strokeDasharray="1" className="fill-card stroke-[rgb(12_15_13/.16)]" data-draw />
      <circle cx={C} cy={C} r={IN} className="fill-none stroke-sky" strokeWidth={1.5} opacity={0} data-pulse />
      {srcs.map((s, i) => {
        const deg = (i * 360) / n;
        const [x1, y1] = polar(IN + 6, deg), [x2, y2] = polar(R, deg);
        const left = deg > 180;
        const g = glyphId(s.id);
        const gx = left ? C - R - 32 : C + R + 18, tx = left ? C - R - 38 : C + R + 38;
        return (
          <g key={s.id} data-src={i} data-state="wait">
            <line x1={x1} y1={y1} x2={x2} y2={y2} pathLength={1} strokeDasharray="1" className="spoke" data-spoke />
            <circle cx={x2} cy={y2} r={4.5} className="node" data-node />
            <circle cx={x2} cy={y2} r={4} className="dot" opacity={0} data-dot />
            <g transform={`rotate(${left ? deg + 90 : deg - 90} ${C} ${C})`} className="lbl" data-label>
              {g ? <use href={`./assets/icons.svg#i-${g}`} x={gx} y={C - 7} width={14} height={14} className="glyph" />
                 : <rect x={gx} y={C - 6} width={12} height={12} rx={3} className="glyph-off" />}
              <text x={tx} y={C + 4.5} textAnchor={left ? "end" : "start"} className="name">
                {sourceName(s.id)}<tspan className="st" data-st />
              </text>
            </g>
          </g>
        );
      })}
    </svg>
  );
}

export function HowItWorks({ run }: { run: Run }) {
  const root = useRef<HTMLElement>(null);
  const pin = useRef<HTMLDivElement>(null);
  const stage = useRef<HTMLDivElement>(null);
  const [step, setStep] = useState(0);
  const cur = useRef(0);
  const srcs = asked(run);
  const slow = Math.max(...srcs.map((s) => s.ms));
  const total = srcs.reduce((a, s) => a + (s.status === "ok" ? s.count ?? 0 : 0), 0);

  useGSAP(() => {
    const mm = gsap.matchMedia();
    mm.add("(min-width: 1024px) and (prefers-reduced-motion: no-preference)", () => {
      const q = gsap.utils.selector(stage);
      const groups = q("[data-src]") as unknown as SVGGElement[];
      const parts = groups.map((g) => ({
        g, dot: g.querySelector<SVGCircleElement>("[data-dot]")!, st: g.querySelector<SVGTSpanElement>("[data-st]")!,
      }));
      const clockEl = q("[data-clock]")[0] as HTMLElement;
      const foundEl = q("[data-found]")[0] as HTMLElement;
      const ansEl = q("[data-ans]")[0] as HTMLElement;
      const clock = { t: 0 };
      const arrived = new Array(srcs.length).fill(false);

      const render = () => {
        const t = clock.t;
        let found = 0, ans = 0;
        srcs.forEach((s, i) => {
          const done = t >= s.ms;
          const { g, dot, st } = parts[i];
          const k = (t - (s.ms - TRAVEL)) / TRAVEL;
          if (!done && k > 0 && s.status !== "rate_limited") {
            const [x, y] = polar(R - (R - IN) * k, (i * 360) / srcs.length);
            dot.setAttribute("cx", String(x)); dot.setAttribute("cy", String(y)); dot.setAttribute("opacity", "1");
            dot.classList.toggle("hollow", s.status !== "ok");
          } else dot.setAttribute("opacity", "0");
          if (done !== arrived[i]) {
            arrived[i] = done;
            g.dataset.state = done ? s.status : t > 0 ? "ask" : "wait";
            st.textContent = done ? (s.status === "ok" ? `  ${s.count}` : `  ${STATUS_TEXT[s.status] ?? s.status}`) : "";
          } else if (!done) g.dataset.state = t > 0 ? "ask" : "wait";
          if (done && s.status === "ok") { found += s.count ?? 0; ans++; }
        });
        clockEl.textContent = fmtSec(t);
        foundEl.textContent = String(found);
        ansEl.textContent = `${ans} of ${srcs.length} answered`;
      };
      render();

      const tl = gsap.timeline({
        defaults: { ease: "none" },
        scrollTrigger: {
          trigger: pin.current, start: "top top", end: "+=3800", pin: true, scrub: 0.7,
          onUpdate: (self) => {
            const p = self.progress;
            const s = p < 0.16 ? 0 : p < 0.6 ? 1 : 2;
            if (s !== cur.current) { cur.current = s; setStep(s); }
            q("[data-bar]").forEach((b, i) => {
              const ranges = [[0, 0.16], [0.16, 0.6], [0.6, 1]];
              const [a, z] = ranges[i];
              (b as HTMLElement).style.transform = `scaleX(${Math.min(1, Math.max(0, (p - a) / (z - a)))})`;
            });
          },
        },
      });
      // Act 1: the station is set up and every sight line drawn
      tl.fromTo(q("[data-draw]"), { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: 1.1, stagger: 0.12 }, 0)
        .fromTo(q("[data-spoke]"), { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: 0.7, stagger: 0.025 }, 0.3)
        .fromTo(q("[data-label]"), { opacity: 0 }, { opacity: 1, duration: 0.5, stagger: 0.025 }, 0.5)
        .fromTo(q("[data-cap]"), { opacity: 0, y: 12 }, { opacity: 1, y: 0, duration: 0.5, ease: "power2.out" }, 0.2)
        .fromTo(q("[data-core]"), { opacity: 0, scale: 0.8 }, { opacity: 1, scale: 1, duration: 0.6, ease: "power2.out" }, 0.9)
      // Act 2: one pulse out, answers back at their real times
        .fromTo(q("[data-pulse]"), { attr: { r: IN }, opacity: 0.9 }, { attr: { r: R }, opacity: 0, duration: 0.7, ease: "power2.out" }, 1.7)
        .to(clock, { t: slow, duration: 4.4, onUpdate: render }, 1.7)
      // Act 3: the station gives way to terrain, posts are pinned where they belong
        .to(q("[data-ans]"), { opacity: 0, duration: 0.6 }, 6.5)
        .to(q("[data-station]"), { opacity: 0, scale: 0.86, duration: 1.1, ease: "power2.in" }, 6.5)
        .fromTo(q("[data-terrain]"), { opacity: 0, scale: 1.14 }, { opacity: 1, scale: 1, duration: 1.4, ease: "power2.out" }, 6.9)
        .fromTo(q("[data-terrain] .bm"), { opacity: 0, y: -40 }, { opacity: 1, y: 0, duration: 0.55, stagger: 0.2, ease: "back.out(2)" }, 7.6)
        .to({}, { duration: 0.9 });
    });
    return () => mm.revert();
  }, { scope: root, dependencies: [run], revertOnUpdate: true });

  return (
    <section ref={root} id="how" aria-labelledby="how-h" className="relative scroll-mt-16 border-y border-line bg-card">
      {/* Desktop with motion: the survey, pinned while you scroll */}
      <div ref={pin} className="hidden h-screen min-h-[720px] items-center overflow-hidden motion-safe:lg:flex">
        <div className="graph absolute inset-0 opacity-60 [mask-image:radial-gradient(ellipse_60%_70%_at_68%_50%,#000_20%,transparent_75%)]" aria-hidden="true" />
        <div className="relative mx-auto grid w-full max-w-[1320px] grid-cols-[minmax(0,360px)_minmax(0,1fr)] items-center gap-10 px-8 pt-16">
          <div>
            <h2 id="how-h" className="title text-[clamp(40px,4.4vw,58px)]">From a hunch to evidence in four seconds</h2>
            <ol className="mt-10 flex flex-col">
              {STEPS.map((s, i) => (
                <li key={s.title} className="border-t border-line py-4">
                  <div className="flex items-center gap-3">
                    <s.icon className={cn("size-[18px] transition-colors duration-300", i === step ? "text-signal" : "text-ink-3")} aria-hidden="true" />
                    <h3 className={cn("text-[18px] font-bold tracking-[-0.02em] transition-colors duration-300", i === step ? "text-ink" : "text-ink-3")}>{s.title}</h3>
                  </div>
                  <div className="mt-3 h-px overflow-hidden bg-line"><div data-bar className="h-full origin-left scale-x-0 bg-ink" /></div>
                  <div className={cn("grid transition-[grid-template-rows,opacity] duration-500 ease-out", i === step ? "grid-rows-[1fr] opacity-100" : "grid-rows-[0fr] opacity-0")}>
                    <div className="overflow-hidden">
                      <p className="pt-3 text-[15px] leading-[1.6] text-ink-2">{s.body}</p>
                      {i === 2 && (
                        <ol className="mt-3 flex flex-col gap-1.5">
                          {run.pain.slice(0, 3).map((p, k) => (
                            <li key={p.url}><a href={p.url} tabIndex={i === step ? 0 : -1} className="flex items-baseline gap-2 text-[14px] hover:underline">
                              <span className="tnum grid size-5 shrink-0 translate-y-[3px] place-items-center rounded-full bg-signal text-[11px] font-bold">{k + 1}</span>
                              <span className="line-clamp-1">{cleanTitle(p)}</span></a></li>
                          ))}
                        </ol>
                      )}
                    </div>
                  </div>
                </li>
              ))}
            </ol>
          </div>

          <div ref={stage} className="flex flex-col items-center gap-3">
            <p data-cap className="z-10 flex max-w-full items-center gap-2 truncate rounded-full bg-card px-3.5 py-1.5 font-mono text-[12px] text-ink-2 shadow-card">
              <span className="text-moss">validate_idea</span><span className="truncate">“{run.idea}”</span>
            </p>
            <div className="relative aspect-square w-[min(70vh,700px)]">
            <div data-station className="station absolute inset-0">
              <Station run={run} />
              <div data-core className="absolute left-1/2 top-1/2 flex -translate-x-1/2 -translate-y-1/2 flex-col items-center text-center">
                <span data-clock className="tnum text-[30px] font-bold leading-none tracking-[-0.03em]">0.0 s</span>
                <span className="mt-1.5 font-mono text-[11px] text-ink-3"><span data-found className="tnum text-ink">0</span> posts</span>
              </div>
            </div>
            <div data-terrain className="absolute inset-[1%] overflow-hidden rounded-[28px] bg-paper opacity-0 shadow-[inset_0_0_0_1px_var(--color-line)]">
              <ContourMap run={run} opts={{ W: 800, H: 800, region: { x: 130, y: 130, w: 540, h: 540, cols: 2 }, labels: true, seed: 7, k: 1.1, step: 10 }} className="absolute inset-0 size-full" label={`${Math.min(8, run.pain.length)} posts pinned on the map`} />
              <p className="absolute bottom-4 left-5 right-5 flex items-center gap-2 text-[13px] text-ink-2"><Mark className="size-4 text-signal" /> {total} posts found. The strongest eight are pinned, each one a link.</p>
            </div>
            </div>
            <p data-ans className="tnum font-mono text-[12px] text-ink-3">0 of {srcs.length} answered</p>
          </div>
        </div>
      </div>

      {/* Phones, tablets and reduced motion: the three steps stacked, each with its scene */}
      <div className="mx-auto max-w-[720px] px-5 py-24 sm:px-8 motion-safe:lg:hidden">
        <h2 className="title text-[clamp(34px,8vw,48px)]">From a hunch to evidence in four seconds</h2>
        <ol className="mt-10 flex flex-col gap-12">
          {STEPS.map((s, i) => (
            <li key={s.title}>
              <div className="flex items-center gap-3"><s.icon className="size-5 text-signal" aria-hidden="true" /><h3 className="text-[19px] font-bold tracking-[-0.02em]">{s.title}</h3></div>
              <p className="mt-2 text-[15px] leading-[1.6] text-ink-2">{s.body}</p>
              <div className="graph mt-5 overflow-hidden rounded-[20px] bg-paper shadow-[inset_0_0_0_1px_var(--color-line)]">
                {i === 0 ? <Ask run={run} /> : i === 1 ? <Lanes run={run} static /> : <Finds run={run} />}
              </div>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
