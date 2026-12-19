import { useMemo, useRef, useState } from "react";
import { RotateCcw, Terminal } from "lucide-react";
import type { Run } from "@/data/runs";
import { gsap, useGSAP, MOTION_OK } from "@/lib/gsap";
import { asked, answered, cleanTitle, fmtSec, laneName, sourceName, UVX } from "@/lib/site";
import { ContourMap } from "@/components/contour-map";
import { Glyph, Mark } from "@/components/ui/glyph";
import { CopyButton } from "@/components/ui/copy-button";
import { cn } from "@/lib/utils";

const STATUS: Record<string, string> = { ok: "", empty: "nothing new", rate_limited: "busy, skipped", timeout: "too slow, dropped", error: "failed", needs_setup: "needs a key" };
const TALLY = [["Pain points", "pain points"], ["Competitors", "competitors"], ["Complaints about competitors", "complaints"], ["Launches", "launches"]] as const;

/** A replay of one recorded validate_idea call: the ask, every source answering on its real timing, then the evidence. */
export function LiveRun({ run, idea }: { run: Run | null; idea: string }) {
  const root = useRef<HTMLDivElement>(null);
  const tl = useRef<gsap.core.Timeline | null>(null);
  const [runs, setRuns] = useState(0);
  const lanes = useMemo(() => (run ? asked(run).slice().sort((a, b) => a.ms - b.ms).slice(0, 11) : []), [run]);
  const slow = run ? Math.max(...asked(run).map((s) => s.ms)) : 1;

  useGSAP(() => {
    if (!run) return;
    const q = gsap.utils.selector(root);
    const mm = gsap.matchMedia();
    mm.add(MOTION_OK, () => {
      const ask = q<HTMLElement>("[data-ask]")[0];
      const full = ask.dataset.ask ?? "";
      const typed = { n: 0 };
      const clock = q<HTMLElement>("[data-clock]")[0];
      const span = 2.4;
      const t = gsap.timeline({ delay: 0.35, defaults: { ease: "power2.out" } });
      t.set(q("[data-reveal]"), { autoAlpha: 0, y: 8 })
        .set(q("[data-lane-bar]"), { scaleX: 0 })
        .set(q("[data-lane-state]"), { autoAlpha: 0 })
        .set(q("[data-lane-wait]"), { autoAlpha: 1 })
        .set(q(".bm"), { scale: 0, autoAlpha: 0 })
        .set(q("[data-find]"), { autoAlpha: 0, x: -10 })
        .to(typed, { n: full.length, duration: Math.min(1.3, full.length * 0.018), ease: "none", onUpdate: () => { ask.textContent = full.slice(0, Math.round(typed.n)); } })
        .to(q("[data-call]"), { autoAlpha: 1, y: 0, duration: 0.35 }, "+=0.1");
      const t0 = t.duration();
      t.to({ ms: 0 }, { ms: slow, duration: span, ease: "none", onUpdate() { clock.textContent = fmtSec(this.targets()[0].ms); } }, t0);
      q<HTMLElement>("[data-lane]").forEach((row) => {
        const at = t0 + (Number(row.dataset.ms) / slow) * span;
        t.to(row.querySelector("[data-lane-bar]"), { scaleX: 1, duration: at - t0, ease: "none" }, t0)
          .to(row.querySelector("[data-lane-wait]"), { autoAlpha: 0, duration: 0.12 }, at)
          .to(row.querySelector("[data-lane-state]"), { autoAlpha: 1, duration: 0.2 }, at);
      });
      t.to(q("[data-done]"), { autoAlpha: 1, y: 0, duration: 0.3 }, t0 + span)
        .to(q("[data-tally]"), { autoAlpha: 1, y: 0, stagger: 0.05, duration: 0.4 }, ">-0.1");
      q<HTMLElement>("[data-count]").forEach((el) => {
        const n = Number(el.dataset.count); const o = { v: 0 };
        t.to(o, { v: n, duration: 0.8, ease: "power2.out", onUpdate: () => { el.textContent = String(Math.round(o.v)); } }, "<");
      });
      t.to(q(".bm"), { scale: 1, autoAlpha: 1, duration: 0.45, ease: "back.out(2.2)", stagger: 0.07 }, t0 + span + 0.15)
        .to(q("[data-find]"), { autoAlpha: 1, x: 0, duration: 0.4, stagger: 0.08 }, "<+0.1");
      tl.current = t;
    });
    return () => mm.revert();
  }, { scope: root, dependencies: [run, runs], revertOnUpdate: true });

  return (
    <div ref={root} className="relative overflow-hidden rounded-[20px] bg-card shadow-window">
      {/* window bar */}
      <div className="flex h-11 items-center gap-3 border-b border-line px-4">
        <div className="flex gap-1.5" aria-hidden="true">
          {[0, 1, 2].map((i) => <span key={i} className="size-2.5 rounded-full bg-[#e4e5e0]" />)}
        </div>
        <div className="flex min-w-0 items-center gap-2 font-mono text-[12px] text-ink-3">
          <Terminal className="size-3.5" aria-hidden="true" /> <span className="truncate">claude · demandscout</span>
        </div>
        {run && (
          <button type="button" onClick={() => setRuns((n) => n + 1)} className="ml-auto inline-flex h-7 items-center gap-1.5 rounded-[7px] px-2 text-[12px] font-bold text-ink-3 transition-colors hover:bg-sunk hover:text-ink">
            <RotateCcw className="size-3" aria-hidden="true" /> Replay
          </button>
        )}
      </div>

      {!run ? (
        <div className="grid min-h-[360px] place-items-center px-6 py-16 text-center">
          <div className="max-w-[520px]">
            <p className="text-[19px] font-bold tracking-[-0.02em]">This idea isn’t recorded on this page</p>
            <p className="mt-2 text-ink-2">Install DemandScout and ask your agent, or run it straight from a terminal:</p>
            <div className="mt-5 flex items-center gap-2 rounded-[12px] bg-ink py-2 pl-4 pr-2 text-left font-mono text-[13px] text-white">
              <span className="min-w-0 flex-1 truncate">{UVX} validate "{idea}"</span>
              <CopyButton text={`${UVX} validate "${idea}"`} tone="dark" />
            </div>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-[minmax(0,1fr)] lg:grid-cols-[minmax(0,1fr)_minmax(0,0.86fr)_minmax(0,1.14fr)]">
          {/* conversation */}
          <div className="flex flex-col gap-5 p-5 sm:p-6 lg:border-r lg:border-line">
            <div>
              <p className="font-mono text-[11px] text-ink-3">you</p>
              <p className="mt-1.5 min-h-[3.1em] text-[15px] leading-[1.5] text-ink" data-ask={`Validate this idea with DemandScout: ${run.idea}`}>
                Validate this idea with DemandScout: {run.idea}
              </p>
            </div>
            <div data-reveal data-call className="flex items-center gap-2 font-mono text-[12px] text-ink-2">
              <span className="rounded-[6px] bg-moss-soft px-1.5 py-0.5 text-moss">validate_idea</span>
              <span className="text-ink-3">{asked(run).length} sources · {answered(run)} answered</span>
            </div>
            <dl className="grid grid-cols-2 gap-x-4 gap-y-3 border-y border-line py-4">
              {TALLY.map(([k, label]) => (
                <div key={k} data-reveal data-tally className="flex items-baseline gap-2">
                  <dt className="tnum text-[28px] font-bold leading-none tracking-[-0.03em]" data-count={run.counts[k]}>{run.counts[k]}</dt>
                  <dd className="text-[13px] text-ink-3">{label}</dd>
                </div>
              ))}
            </dl>
            <ol className="flex flex-col gap-2.5">
              {run.pain.slice(0, 4).map((p, i) => (
                <li key={p.url} data-find className="flex gap-2.5">
                  <span className="tnum mt-0.5 grid size-5 shrink-0 place-items-center rounded-full bg-signal text-[11px] font-bold text-ink">{i + 1}</span>
                  <div className="min-w-0">
                    <p className="truncate text-[14px] font-bold leading-snug">{cleanTitle(p)}</p>
                    <p className="font-mono text-[11px] text-ink-3">#{p.tag} · {sourceName(p.source)}</p>
                  </div>
                </li>
              ))}
            </ol>
          </div>

          {/* sources answering */}
          <div className="hidden flex-col p-5 sm:p-6 lg:flex lg:border-r lg:border-line">
            <div className="mb-3 flex items-baseline justify-between">
              <p className="text-[13px] font-bold">Every source at once</p>
              <p className="tnum font-mono text-[12px] text-ink-3" data-clock>{fmtSec(slow)}</p>
            </div>
            <ul className="flex flex-col">
              {lanes.map((s) => (
                <li key={s.id} data-lane data-ms={s.ms} className="grid h-[30px] grid-cols-[16px_minmax(0,1fr)_auto] items-center gap-2.5 text-[13px]">
                  <Glyph id={s.id} className="text-ink-2" />
                  <div className="relative min-w-0">
                    <span className="block truncate text-ink-2">{laneName(s.id)}</span>
                    <span data-lane-bar className="absolute -bottom-1 left-0 h-px origin-left bg-line-2" style={{ width: `${(s.ms / slow) * 100}%` }} />
                  </div>
                  <span className="relative text-right font-mono text-[11px]">
                    <span data-lane-wait className="invisible absolute right-0 text-ink-3 opacity-0">…</span>
                    <span data-lane-state className={cn("inline-flex items-center gap-1.5", s.status === "ok" ? "text-ink" : "text-ink-3")}>
                      {s.status === "ok" ? <><span className="size-1.5 rounded-full bg-moss" />{fmtSec(s.ms)} · {s.count}</> : STATUS[s.status]}
                    </span>
                  </span>
                </li>
              ))}
            </ul>
            <p data-reveal data-done className="mt-auto pt-3 text-[12px] text-ink-3">Slow sources are dropped, not waited for.</p>
          </div>

          {/* map */}
          <div className="relative min-h-[300px] bg-paper">
            <div className="graph absolute inset-0" aria-hidden="true" />
            <ContourMap run={run} opts={{ W: 700, H: 620, region: { x: 90, y: 80, w: 520, h: 470, cols: 2 }, seed: 11, k: 0.9, step: 10 }} className="absolute inset-0 size-full" label={`Map of the ${Math.min(8, run.pain.length)} strongest posts`} />
            <p className="absolute bottom-3 left-4 right-4 flex items-center gap-1.5 text-[12px] text-ink-3">
              <Mark className="size-3.5 text-signal" /> Each point is a real post, with a link and a date
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
