import { StrictMode } from "react";
import { createRoot, hydrateRoot } from "react-dom/client";
import "./index.css";
import { App } from "./app";
import { OG } from "@/lib/site";

const el = document.getElementById("root")!;
const app = <StrictMode><App /></StrictMode>;
// The build puts the rendered page in #root; take it over in place. The ?og card is rendered fresh.
if (el.hasChildNodes() && !OG) hydrateRoot(el, app);
else { el.textContent = ""; createRoot(el).render(app); }
