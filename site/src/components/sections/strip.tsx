import { useRef } from "react";
import { gsap, useGSAP, MOTION_OK } from "@/lib/gsap";
import { READY, SOURCES, laneName } from "@/lib/site";
import { Glyph } from "@/components/ui/glyph";

/** The source wall slides sideways only while the page scrolls past it. */
export function SourceStrip() {
  const root = useRef<HTMLElement>(null);
  useGSAP(() => {
    const mm = gsap.matchMedia();
    mm.add(MOTION_OK, () => {
      gsap.utils.toArray<HTMLElement>("[data-row]").forEach((row, i) => {
        const dist = row.scrollWidth - row.parentElement!.clientWidth;
        gsap.fromTo(row, { x: i % 2 ? -dist : 0 }, { x: i % 2 ? 0 : -dist, ease: "none", scrollTrigger: { trigger: root.current, start: "top bottom", end: "bottom top", scrub: 0.4 } });
      });
    });
    return () => mm.revert();
  }, { scope: root });
  const half = Math.ceil(SOURCES.length / 2);
  const rows = [SOURCES.slice(0, half), SOURCES.slice(half)];
  return (
    <section ref={root} aria-labelledby="strip-h" className="relative overflow-hidden py-20 sm:py-28">
      <h2 id="strip-h" className="mx-auto max-w-[1200px] px-5 text-center text-[19px] tracking-[-0.015em] text-ink-2 sm:px-8 sm:text-[21px]">
        <b className="text-ink">{SOURCES.length} sources, asked at once.</b> {READY.length} need no setup.
      </h2>
      <div className="fade-x mt-10 flex flex-col gap-3">
        {rows.map((r, i) => (
          <div key={i} className="overflow-hidden">
            <ul data-row className="flex w-max gap-3 px-[8vw] motion-reduce:w-auto motion-reduce:flex-wrap motion-reduce:justify-center">
              {r.map((s) => (
                <li key={s.id} className="flex h-11 items-center gap-2.5 rounded-[12px] bg-card px-4 text-[14px] text-ink-2 shadow-card">
                  <Glyph id={s.id} className="size-4 text-ink" />
                  {laneName(s.id)}
                  {s.setup && <span className="rounded-[5px] bg-sunk px-1.5 font-mono text-[11px] text-ink-3">key</span>}
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </section>
  );
}
