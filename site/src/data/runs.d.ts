export type Status = "ok" | "empty" | "needs_setup" | "rate_limited" | "timeout" | "error";
export interface Post { title: string; url: string; source: string; tag?: string; date?: string; snippet?: string; votes?: number; comments?: number }
export interface Run {
  key: string; idea: string;
  counts: Record<"Demand" | "Pain points" | "Competitors" | "Complaints about competitors" | "Launches", number>;
  pain: Post[]; competitors: Post[]; complaints: Post[];
  slowest_ms: number; sources_asked: number;
  statuses: { id: string; status: Status; ms: number; count: number }[];
}
export interface Source { id: string; name: string; via: string; setup: boolean }
export const RUNS: Run[];
export const SOURCES: Source[];
