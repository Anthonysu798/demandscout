import { useEffect, useLayoutEffect, useRef } from "react";
import type { Run } from "@/data/runs";
import { drawMap, PAPER } from "@/lib/terrain";
import { cn } from "@/lib/utils";

type Opts = Parameters<typeof drawMap>[2];
export const BLANK: Opts["bands"] = [[251, 251, 248], [251, 251, 248], [251, 251, 248], [251, 251, 248], [251, 251, 248]];

/** A contour map where each red benchmark is one real post from the run. */
export function ContourMap({ run, opts, active = -1, draw = false, className, onMarks, label }: {
  run: Run | null; opts: Opts; active?: number; draw?: boolean; className?: string; label?: string;
  onMarks?: (marks: { m: SVGGElement; x: number; y: number }[]) => void;
}) {
  const ref = useRef<SVGSVGElement>(null);
  const marks = useRef<SVGGElement[]>([]);
  const key = JSON.stringify(opts);
  useLayoutEffect(() => {
    if (!ref.current) return;
    const pts = drawMap(ref.current, run, { bands: PAPER, grid: false, ...opts });
    marks.current = pts.map((p) => p.m);
    onMarks?.(pts);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [run, key]);
  useEffect(() => {
    marks.current.forEach((m, i) => m.classList.toggle("on", i === active));
    ref.current?.classList.toggle("focusing", active >= 0);
  }, [active, run]);
  return <svg ref={ref} role={label ? "img" : undefined} aria-label={label} aria-hidden={label ? undefined : true} className={cn("map block", draw && "draw", className)} preserveAspectRatio="xMidYMid slice" />;
}
