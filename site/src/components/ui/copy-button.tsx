import { useEffect, useRef, useState } from "react";
import { Check, Copy } from "lucide-react";
import { cn } from "@/lib/utils";

async function copyText(text: string) {
  try { await navigator.clipboard.writeText(text); return true; }
  catch {
    const t = document.createElement("textarea");
    t.value = text; t.setAttribute("readonly", ""); t.style.position = "fixed"; t.style.opacity = "0";
    document.body.append(t); t.select();
    const ok = document.execCommand("copy"); t.remove(); return ok;
  }
}

/** Copy with a crossfading icon and a label that says what happened. */
export function CopyButton({ text, label = "Copy", className, tone = "light" }: { text: string; label?: string; className?: string; tone?: "light" | "dark" }) {
  const [done, setDone] = useState(false);
  const timer = useRef<number>(0);
  useEffect(() => () => clearTimeout(timer.current), []);
  return (
    <button
      type="button"
      onClick={async () => { if (await copyText(text)) { setDone(true); clearTimeout(timer.current); timer.current = window.setTimeout(() => setDone(false), 1600); } }}
      className={cn(
        "inline-flex h-8 shrink-0 items-center gap-1.5 rounded-[8px] px-2.5 text-[13px] font-bold transition-[background-color,color,transform] duration-200 active:scale-95",
        tone === "light" ? "bg-card text-ink shadow-card hover:bg-sunk" : "bg-white/10 text-white hover:bg-white/16",
        className,
      )}
    >
      <span className="relative size-3.5" aria-hidden="true">
        <Copy className={cn("absolute inset-0 size-3.5 transition-[opacity,transform] duration-200", done && "scale-50 opacity-0")} />
        <Check className={cn("absolute inset-0 size-3.5 text-moss transition-[opacity,transform] duration-200", tone === "dark" && "text-[#a6d88f]", !done && "scale-50 opacity-0")} strokeWidth={2.5} />
      </span>
      <span aria-live="polite">{done ? "Copied" : label}</span>
    </button>
  );
}
