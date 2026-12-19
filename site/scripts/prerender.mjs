// Puts the server-rendered page into dist/index.html, then removes the temporary SSR bundle.
import { readFileSync, writeFileSync, rmSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const root = resolve(import.meta.dirname, "..");
const { render, FAQ } = await import(pathToFileURL(resolve(root, "dist-ssr/entry-server.js")).href);
const file = resolve(root, "dist/index.html");
const page = readFileSync(file, "utf8");
const marker = '<div id="root"></div>';
if (!page.includes(marker)) throw new Error("prerender: #root not found in dist/index.html");
const html = render();
writeFileSync(file, page.replace(marker, `<div id="root">${html}</div>`));
// Plain-text copies for AI engines and agents: llms.txt from the repo, and llms-full.txt with every question answered.
const SITE = "https://anthonysu798.github.io/demandscout/";
const llms = readFileSync(resolve(root, "../llms.txt"), "utf8");
writeFileSync(resolve(root, "dist/llms.txt"), llms);
writeFileSync(resolve(root, "dist/llms-full.txt"), `${llms.trimEnd()}\n\n## Questions and answers\n\n${FAQ.map((f) => `### ${f.q}\n\n${f.a}`).join("\n\n")}\n`);
writeFileSync(resolve(root, "dist/sitemap.xml"), `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n  <url><loc>${SITE}</loc><lastmod>${new Date().toISOString().slice(0, 10)}</lastmod></url>\n</urlset>\n`);
rmSync(resolve(root, "dist-ssr"), { recursive: true, force: true });
console.log(`prerender: ${Math.round(html.length / 1024)} KB of HTML in dist/index.html`);
