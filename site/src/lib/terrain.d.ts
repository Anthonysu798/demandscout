import type { Run } from "../data/runs";
type RGB = [number, number, number];
export const NAMES: Record<string, string>;
export const LANE: Record<string, string>;
export const PAPER: RGB[];
export const NIGHT: RGB[];
export function clean(s: string): string;
export function esc(s: string): string;
export function drawMap(svg: SVGSVGElement, run: Run | null, opts: {
  W: number; H: number; region: { x: number; y: number; w: number; h: number; cols: number };
  labels?: boolean; seed?: number; k?: number; step?: number; bands?: RGB[]; grid?: boolean;
}): { m: SVGGElement; x: number; y: number }[];
