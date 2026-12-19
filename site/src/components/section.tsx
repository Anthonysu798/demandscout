import { useRef, type ReactNode } from "react";
import { gsap, ScrollTrigger, SplitText, useGSAP, MOTION_OK } from "@/lib/gsap";
import { cn } from "@/lib/utils";

/** Fades and lifts every [data-up] child once, in batches, as it scrolls in. */
export function useReveal() {
  const ref = useRef<HTMLElement>(null);
  useGSAP(() => {
    const mm = gsap.matchMedia();
    mm.add(MOTION_OK, () => {
      // Titles rise out of their own line, like type set on the sheet
      gsap.utils.toArray<HTMLElement>("[data-title]", ref.current).forEach((h) => {
        const split = SplitText.create(h, { type: "lines", mask: "lines", linesClass: "pb-[0.06em] -mb-[0.06em]" });
        gsap.from(split.lines, { yPercent: 105, duration: 1, stagger: 0.09, ease: "expo.out", scrollTrigger: { trigger: h, start: "top 86%", once: true } });
      });
      const els = gsap.utils.toArray<HTMLElement>("[data-up]", ref.current);
      gsap.set(els, { autoAlpha: 0, y: 22 });
      ScrollTrigger.batch(els, {
        start: "top 88%", once: true,
        onEnter: (b) => gsap.to(b, { autoAlpha: 1, y: 0, duration: 0.8, stagger: 0.07, ease: "power3.out", overwrite: true }),
      });
    });
    return () => mm.revert();
  }, { scope: ref });
  return ref;
}

export function Section({ id, className, children, labelledBy }: { id?: string; className?: string; children: ReactNode; labelledBy?: string }) {
  const ref = useReveal();
  return (
    <section ref={ref} id={id} aria-labelledby={labelledBy} className={cn("relative scroll-mt-20 py-24 sm:py-32", className)}>
      <div className="mx-auto max-w-[1200px] px-5 sm:px-8">{children}</div>
    </section>
  );
}

export function Head({ id, title, lede, className, align = "left" }: { id: string; title: ReactNode; lede?: ReactNode; className?: string; align?: "left" | "split" }) {
  return (
    <div className={cn(align === "split" ? "grid gap-6 md:grid-cols-[minmax(0,1.1fr)_minmax(0,0.9fr)] md:items-end" : "max-w-[760px]", className)}>
      <h2 id={id} data-title className="title text-[clamp(34px,4.8vw,60px)]">{title}</h2>
      {lede && <p data-up className={cn("text-[17px] leading-[1.6] text-ink-2 sm:text-[18px]", align === "left" && "mt-5 max-w-[60ch]")}>{lede}</p>}
    </div>
  );
}
