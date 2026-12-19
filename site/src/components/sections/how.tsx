import { useRef, useState, type CSSProperties } from "react";
import { LoaderCircle, MessageSquareText, Radar, ListChecks } from "lucide-react";
import type { Run } from "@/data/runs";
import { gsap, ScrollTrigger, useGSAP } from "@/lib/gsap";
import { asked, cleanTitle, fmtSec, laneName, sourceName } from "@/lib/site";
import { Glyph } from "@/components/ui/glyph";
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

export function HowItWorks({ run }: { run: Run }) {
  const root = useRef<HTMLElement>(null);
  const pin = useRef<HTMLDivElement>(null);
  const stage = useRef<HTMLDivElement>(null);
  const bar = useRef<HTMLDivElement>(null);
  const [step, setStep] = useState(0);
  const cur = useRef(0);
  const slow = Math.max(...asked(run).map((s) => s.ms));

  useGSAP(() => {
    const mm = gsap.matchMedia();
    mm.add("(min-width: 1024px) and (prefers-reduced-motion: no-preference)", () => {
      ScrollTrigger.create({
        trigger: pin.current, start: "top top", end: "+=2200", pin: true, scrub: true,
        onUpdate: (self) => {
          const p = self.progress;
          const s = p < 0.28 ? 0 : p < 0.72 ? 1 : 2;
          if (s !== cur.current) { cur.current = s; setStep(s); }
          const lp = Math.min(1, Math.max(0, (p - 0.3) / 0.36));
          stage.current?.style.setProperty("--p", String(lp));
          const c = stage.current?.querySelector<HTMLElement>("[data-clock]");
          if (c) c.textContent = fmtSec(lp * slow);
          if (bar.current) bar.current.style.transform = `scaleX(${p})`;
        },
      });
    });
    mm.add("(min-width: 1024px) and (prefers-reduced-motion: reduce)", () => { stage.current?.style.setProperty("--p", "1"); });
    return () => mm.revert();
  }, { scope: root, dependencies: [run], revertOnUpdate: true });

  const scenes = [<Ask run={run} />, <Lanes run={run} />, <Finds run={run} />];
  return (
    <section ref={root} id="how" aria-labelledby="how-h" className="relative scroll-mt-16 border-y border-line bg-card">
      {/* Desktop: pinned, the stage changes as you scroll */}
      <div ref={pin} className="hidden min-h-screen items-center motion-safe:lg:flex">
        <div className="mx-auto grid w-full max-w-[1200px] grid-cols-[minmax(0,0.85fr)_minmax(0,1.15fr)] items-center gap-16 px-8">
          <div>
            <h2 id="how-h" className="title text-[clamp(40px,4.6vw,60px)]">From a hunch to evidence in four seconds</h2>
            <ol className="mt-10 flex flex-col gap-2">
              {STEPS.map((s, i) => (
                <li key={s.title} className={cn("rounded-[16px] p-5 transition-[background-color,box-shadow,opacity] duration-500", i === step ? "bg-paper shadow-card" : "opacity-55")}>
                  <div className="flex items-center gap-3">
                    <s.icon className={cn("size-5 transition-colors", i === step ? "text-signal" : "text-ink-3")} aria-hidden="true" />
                    <h3 className="text-[19px] font-bold tracking-[-0.02em]">{s.title}</h3>
                  </div>
                  <div className={cn("grid transition-[grid-template-rows,opacity] duration-500", i === step ? "grid-rows-[1fr] opacity-100" : "grid-rows-[0fr] opacity-0")}>
                    <p className="overflow-hidden pl-8 pt-2 text-[15px] leading-[1.6] text-ink-2">{s.body}</p>
                  </div>
                </li>
              ))}
            </ol>
            <div className="mt-8 h-[2px] overflow-hidden rounded-full bg-line"><div ref={bar} className="h-full origin-left scale-x-0 bg-ink" /></div>
          </div>
          <div ref={stage} className="graph relative h-[540px] overflow-hidden rounded-[24px] bg-paper shadow-[inset_0_0_0_1px_var(--color-line)]">
            {scenes.map((sc, i) => (
              <div key={i} aria-hidden={i !== step} className={cn("absolute inset-0 transition-[opacity,transform] duration-500 ease-out", i === step ? "opacity-100" : "pointer-events-none translate-y-3 opacity-0")}>{sc}</div>
            ))}
          </div>
        </div>
      </div>

      {/* Phones and tablets: the three steps stacked, each with its scene */}
      <div className="mx-auto max-w-[720px] px-5 py-24 sm:px-8 motion-safe:lg:hidden">
        <h2 className="title text-[clamp(34px,8vw,48px)]">From a hunch to evidence in four seconds</h2>
        <ol className="mt-10 flex flex-col gap-12">
          {STEPS.map((s, i) => (
            <li key={s.title}>
              <div className="flex items-center gap-3"><s.icon className="size-5 text-signal" aria-hidden="true" /><h3 className="text-[19px] font-bold tracking-[-0.02em]">{s.title}</h3></div>
              <p className="mt-2 text-[15px] leading-[1.6] text-ink-2">{s.body}</p>
              <div className="graph mt-5 overflow-hidden rounded-[20px] bg-paper shadow-[inset_0_0_0_1px_var(--color-line)]">
                {i === 1 ? <Lanes run={run} static /> : scenes[i]}
              </div>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
