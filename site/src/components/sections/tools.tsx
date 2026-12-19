import type { ReactNode } from "react";
import { BookOpenText, Flame, Users } from "lucide-react";
import type { Run } from "@/data/runs";
import { cleanTitle, NEEDS_SETUP, READY, SOURCES, sourceName, TAGS } from "@/lib/site";
import { Glyph } from "@/components/ui/glyph";
import { Head, Section } from "@/components/section";
import { cn } from "@/lib/utils";

/** A card with a soft cursor-following light (neutral, no colour wash). */
function Card({ name, body, className, children, icon }: { name: string; body: string; className?: string; children?: ReactNode; icon?: ReactNode }) {
  return (
    <article
      data-up
      onPointerMove={(e) => { const r = e.currentTarget.getBoundingClientRect(); e.currentTarget.style.setProperty("--x", `${e.clientX - r.left}px`); e.currentTarget.style.setProperty("--y", `${e.clientY - r.top}px`); }}
      className={cn(
        "group relative flex flex-col overflow-hidden rounded-[22px] bg-card p-6 shadow-card transition-shadow duration-300 hover:shadow-window sm:p-7",
        "before:pointer-events-none before:absolute before:inset-0 before:opacity-0 before:transition-opacity before:duration-300 before:[background:radial-gradient(420px_circle_at_var(--x)_var(--y),rgb(12_15_13/.045),transparent_60%)] hover:before:opacity-100",
        className,
      )}
    >
      <div className="relative flex items-center gap-2.5">
        {icon}
        <h3 className="font-mono text-[15px] font-normal text-ink">{name}</h3>
      </div>
      <p className="relative mt-2 max-w-[44ch] text-[15px] leading-[1.55] text-ink-2">{body}</p>
      {children && <div className="relative mt-6 flex-1">{children}</div>}
    </article>
  );
}

export function Tools({ run }: { run: Run }) {
  const tagCount = (t: string) => run.pain.filter((p) => p.tag === t).length;
  const status = Object.fromEntries(run.statuses.map((s) => [s.id, s.status]));
  return (
    <Section id="tools" labelledBy="tools-h">
      <Head id="tools-h" title="Eight tools your agent can call" lede="Each one answers in a few seconds and lists which sources answered. Here they are with this page’s recorded run." />
      <div className="mt-14 grid gap-4 md:grid-cols-6">
        <Card name="validate_idea" className="md:col-span-3 md:row-span-2" body="Demand, pain points, competitors with prices and ratings, complaints about them, past launches. One call.">
          <div className="rounded-[14px] bg-paper p-4 shadow-[inset_0_0_0_1px_var(--color-line)]">
            <dl className="grid grid-cols-3 gap-3 border-b border-line pb-4">
              {([["Pain points", "pain points"], ["Competitors", "competitors"], ["Complaints about competitors", "complaints"]] as const).map(([k, l]) => (
                <div key={k}><dt className="tnum text-[30px] font-bold leading-none tracking-[-0.03em]">{run.counts[k]}</dt><dd className="mt-1 text-[12.5px] text-ink-3">{l}</dd></div>
              ))}
            </dl>
            <ul className="mt-3 flex flex-col">
              {run.pain.slice(0, 4).map((p, i) => (
                <li key={p.url} className="flex items-center gap-3 py-2 text-[14px]">
                  <span className="tnum grid size-5 shrink-0 place-items-center rounded-full bg-signal text-[11px] font-bold">{i + 1}</span>
                  <span className="min-w-0 flex-1 truncate">{cleanTitle(p)}</span>
                  <span className="shrink-0 font-mono text-[11px] text-ink-3">#{p.tag}</span>
                </li>
              ))}
            </ul>
          </div>
        </Card>
        <Card name="pain_points" className="md:col-span-3" body="Posts and reviews where people wish, ask, would pay, want an alternative or complain.">
          <ul className="flex flex-wrap gap-2">
            {TAGS.map(({ tag }) => {
              const n = tagCount(tag);
              return (
                <li key={tag} className={cn("inline-flex h-8 items-center gap-2 rounded-[9px] px-2.5 font-mono text-[12.5px]", n ? "bg-signal-soft text-signal-ink" : "bg-sunk text-ink-3")}>
                  #{tag}{n > 0 && <span className="tnum rounded-[5px] bg-card px-1.5 text-ink">{n}</span>}
                </li>
              );
            })}
          </ul>
        </Card>
        <Card name="competitors" className="md:col-span-3" body="Who already does it, with price, rating and review counts.">
          <ul className="divide-y divide-line">
            {run.competitors.slice(0, 3).map((c) => (
              <li key={c.url} className="flex items-center gap-3 py-2 text-[14px]">
                <Glyph id={c.source} className="size-3.5 text-ink-2" />
                <span className="min-w-0 flex-1 truncate">{c.title}</span>
                <span className="shrink-0 font-mono text-[11px] text-ink-3">{sourceName(c.source)}</span>
              </li>
            ))}
          </ul>
        </Card>
        <Card name="find_users" className="md:col-span-2" icon={<Users className="size-4 text-ink-3" aria-hidden="true" />} body="Communities, live threads, each subreddit’s self-promotion rules, launch directories." />
        <Card name="trending" className="md:col-span-2" icon={<Flame className="size-4 text-ink-3" aria-hidden="true" />} body="What’s hot this day, week or month, optionally within a topic." />
        <Card name="read" className="md:col-span-2" icon={<BookOpenText className="size-4 text-ink-3" aria-hidden="true" />} body="One X, Reddit or Hacker News post in full, with its replies." />
        <Card name="search" className="md:col-span-3" body="Everything about a query, from every source at once.">
          <ul className="grid grid-cols-[repeat(auto-fill,minmax(30px,1fr))] gap-1.5" aria-label="Sources in the recorded run">
            {SOURCES.map((s) => {
              const st = status[s.id];
              return (
                <li key={s.id} title={`${sourceName(s.id)}: ${st ? st.replace("_", " ") : "not asked"}`}
                  className={cn("grid aspect-square place-items-center rounded-[8px] transition-transform duration-200 hover:-translate-y-0.5",
                    st === "ok" ? "bg-ink text-white" : st === "empty" ? "bg-sunk text-ink-2" : "bg-card text-ink-3 shadow-[inset_0_0_0_1px_var(--color-line-2)]")}>
                  <Glyph id={s.id} className="size-3.5" />
                </li>
              );
            })}
          </ul>
          <p className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-[12px] text-ink-3">
            <span className="inline-flex items-center gap-1.5"><span className="size-2.5 rounded-[3px] bg-ink" />answered</span>
            <span className="inline-flex items-center gap-1.5"><span className="size-2.5 rounded-[3px] bg-sunk shadow-[inset_0_0_0_1px_var(--color-line-2)]" />nothing new</span>
            <span className="inline-flex items-center gap-1.5"><span className="size-2.5 rounded-[3px] bg-card shadow-[inset_0_0_0_1px_var(--color-line-2)]" />busy or needs a key</span>
          </p>
        </Card>
        <Card name="sources" className="md:col-span-3" body="Which sources are ready, and what each free key unlocks.">
          <div className="flex h-2.5 overflow-hidden rounded-full bg-sunk" role="img" aria-label={`${READY.length} of ${SOURCES.length} sources ready with no setup`}>
            <span className="h-full bg-moss" style={{ width: `${(READY.length / SOURCES.length) * 100}%` }} />
          </div>
          <p className="mt-3 text-[14px] text-ink-2"><b className="tnum text-ink">{READY.length}</b> ready with no setup · <b className="tnum text-ink">{NEEDS_SETUP.length}</b> with a free key or a search engine</p>
        </Card>
      </div>
    </Section>
  );
}
