import { StrictMode } from "react";
import { renderToString } from "react-dom/server";
import { App } from "./app";

/** Renders the page to HTML at build time, so crawlers and AI engines read the full text without running JavaScript. */
export function render() {
  return renderToString(<StrictMode><App /></StrictMode>);
}

export { FAQ } from "./lib/site";
