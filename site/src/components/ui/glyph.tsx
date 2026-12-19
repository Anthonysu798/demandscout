import { glyphId } from "@/lib/site";
import { cn } from "@/lib/utils";

/** One-colour source and client marks from Simple Icons (CC0), drawn in the current text colour. */
export function Glyph({ id, className }: { id: string; className?: string }) {
  const g = glyphId(id);
  if (!g) return <span aria-hidden="true" className={cn("inline-block size-3.5 rounded-[4px] bg-current opacity-25", className)} />;
  return (
    <svg aria-hidden="true" className={cn("size-3.5 shrink-0 fill-current", className)}>
      <use href={`./assets/icons.svg#i-${g}`} />
    </svg>
  );
}

/** The benchmark mark: a surveyor's triangle with a point. Every real post is marked with one. */
export function Mark({ className, filled }: { className?: string; filled?: boolean }) {
  return (
    <svg viewBox="0 0 32 32" aria-hidden="true" className={cn("size-5 shrink-0", className)}>
      <path d="M16 4 29 27H3Z" fill={filled ? "currentColor" : "none"} stroke="currentColor" strokeWidth="2.6" strokeLinejoin="round" />
      <circle cx="16" cy="19" r="3" fill={filled ? "#fff" : "currentColor"} />
    </svg>
  );
}
