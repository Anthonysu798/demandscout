import { useLayoutEffect, useRef, useState } from "react";
import { DEFAULT_IDEA, findRun, OG, RUNS } from "@/lib/site";
import type { Run } from "@/data/runs";
import { Hero, Nav } from "@/components/sections/hero";
import { SourceStrip } from "@/components/sections/strip";
import { Manifesto } from "@/components/sections/manifesto";
import { HowItWorks } from "@/components/sections/how";
import { Evidence } from "@/components/sections/evidence";
import { Tools } from "@/components/sections/tools";
import { Close, Faq, Fair, Film, Footer, Install, OgCard, Prompts } from "@/components/sections/rest";

export function App() {
  const [idea, setIdea] = useState(DEFAULT_IDEA);
  const run = findRun(idea);
  // Sections below the hero keep showing the last recorded run while the visitor types something new.
  const last = useRef<Run>(RUNS[0]);
  if (run) last.current = run;
  const shown = last.current;

  // Children set their animation start states in layout effects, which run before this one; then the page shows.
  useLayoutEffect(() => { document.documentElement.classList.add("ready"); }, []);

  if (OG) return <OgCard />;
  return (
    <>
      <Nav />
      <main id="main">
        <Hero idea={idea} run={run} onIdea={(t) => setIdea(t || DEFAULT_IDEA)} />
        <SourceStrip />
        <Manifesto />
        <HowItWorks run={shown} />
        <Evidence run={shown} />
        <Tools run={shown} />
        <Film />
        <Install />
        <Prompts idea={idea} />
        <Fair />
        <Faq />
        <Close />
      </main>
      <Footer />
    </>
  );
}
