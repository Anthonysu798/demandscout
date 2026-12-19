import { useRef } from "react";
import { gsap, SplitText, useGSAP, MOTION_OK } from "@/lib/gsap";

/** One sentence that fills with ink as you read it, and marks the part that matters. */
export function Manifesto() {
  const root = useRef<HTMLElement>(null);
  useGSAP(() => {
    const mm = gsap.matchMedia();
    mm.add(MOTION_OK, () => {
      const text = root.current!.querySelector<HTMLElement>("[data-ink]")!;
      const split = SplitText.create(text, { type: "words" });
      const tl = gsap.timeline({ scrollTrigger: { trigger: text, start: "top 78%", end: "bottom 42%", scrub: 0.5 } });
      tl.fromTo(split.words, { opacity: 0.14 }, { opacity: 1, stagger: 0.12, ease: "none", duration: 0.4 })
        .fromTo("[data-hl]", { backgroundSize: "0% 100%" }, { backgroundSize: "100% 100%", ease: "none", duration: 1.2 }, "<45%");
    });
    return () => mm.revert();
  }, { scope: root });

  return (
    <section ref={root} aria-label="Why DemandScout" className="px-5 py-28 sm:px-8 sm:py-40">
      <p data-ink className="mx-auto max-w-[1060px] text-[clamp(28px,4.2vw,54px)] font-bold leading-[1.14] tracking-[-0.032em]">
        Ask a model whether your idea is worth building and you get a guess. DemandScout sends your agent to look instead, and it comes back with{" "}
        <span data-hl className="bg-[linear-gradient(transparent_60%,#ffd9cd_60%,#ffd9cd_92%,transparent_92%)] bg-no-repeat [box-decoration-break:clone]">what people actually posted</span>, each with a link and a date. Then it’s your call.
      </p>
    </section>
  );
}
