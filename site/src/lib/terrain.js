import { SOURCES } from "../data/runs.js";
export const NS = "http://www.w3.org/2000/svg";
export const NAMES = Object.fromEntries(SOURCES.map((s) => [s.id, s.name.replace(" (via web search)", "").replace(" (via x.md)", "").replace(" (official API)", "").replace(" (Arctic Shift)", "").replace("X / Twitter", "X")]));
export const LANE = Object.fromEntries(SOURCES.map((s) => [s.id, s.name.replace(" (via web search)", ", web search").replace(" (via x.md)", ", x.md").replace(" (official API)", " API").replace(" (Arctic Shift)", "").replace("X / Twitter", "X")]));
export const clean = (s) => String(s ?? "").replace(/^…\S*\s/, "…");
export const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

/* ---------- terrain: a heightfield with one hill per piece of evidence ---------- */
export function rng(seed) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 2 ** 32); }
export function hash(str) { let h = 2166136261; for (const c of str) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return h >>> 0; }

export function field(points, W, H, seed) {
  const r = rng(seed);
  const ridges = Array.from({ length: 9 }, () => ({ x: r() * W, y: r() * H, s: (0.08 + r() * 0.12) * W, h: 0.2 + r() * 0.3 }));
  const hills = [...ridges, ...points.map((p) => ({ x: p.x, y: p.y, s: p.s, h: p.h }))];
  return (x, y) => {
    let v = 0;
    for (const k of hills) { const dx = x - k.x, dy = y - k.y; v += k.h * Math.exp(-(dx * dx + dy * dy) / (2 * k.s * k.s)); }
    return v + 0.04 * Math.sin(x / 37 + y / 53) + 0.03 * Math.cos(x / 23 - y / 41);
  };
}

export function contours(f, W, H, step, levels) {
  const cols = Math.ceil(W / step) + 1, rows = Math.ceil(H / step) + 1;
  const g = new Float32Array(cols * rows);
  for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) g[j * cols + i] = f(i * step, j * step);
  const out = [];
  levels.forEach((lv, li) => {
    const segs = [];
    for (let j = 0; j < rows - 1; j++) for (let i = 0; i < cols - 1; i++) {
      const a = g[j * cols + i], b = g[j * cols + i + 1], c = g[(j + 1) * cols + i + 1], d = g[(j + 1) * cols + i];
      const idx = (a > lv) | ((b > lv) << 1) | ((c > lv) << 2) | ((d > lv) << 3);
      if (idx === 0 || idx === 15) continue;
      const x = i * step, y = j * step, t = (p, q) => (lv - p) / (q - p);
      const T = [x + step * t(a, b), y], R = [x + step, y + step * t(b, c)], B = [x + step * t(d, c), y + step], L = [x, y + step * t(a, d)];
      const map = { 1: [[L, T]], 2: [[T, R]], 3: [[L, R]], 4: [[R, B]], 5: [[L, T], [R, B]], 6: [[T, B]], 7: [[L, B]], 8: [[B, L]], 9: [[B, T]], 10: [[T, R], [B, L]], 11: [[B, R]], 12: [[R, L]], 13: [[R, T]], 14: [[T, L]] };
      segs.push(...map[idx]);
    }
    // join segments into polylines so each contour draws as one stroke
    const key = (p) => `${p[0].toFixed(1)},${p[1].toFixed(1)}`;
    const ends = new Map();
    segs.forEach((s, k) => { for (const p of s) { const kk = key(p); (ends.get(kk) || ends.set(kk, []).get(kk)).push(k); } });
    const used = new Uint8Array(segs.length);
    for (let k = 0; k < segs.length; k++) {
      if (used[k]) continue;
      used[k] = 1; const line = [...segs[k]];
      for (const dir of [1, 0]) {
        for (;;) {
          const tip = dir ? line[line.length - 1] : line[0];
          const next = (ends.get(key(tip)) || []).find((n) => !used[n]);
          if (next === undefined) break;
          used[next] = 1;
          const [p, q] = segs[next];
          const add = key(p) === key(tip) ? q : p;
          dir ? line.push(add) : line.unshift(add);
        }
      }
      if (line.length > 3) out.push({ li, d: "M" + line.map((p) => `${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join("L") });
    }
  });
  return out;
}

export const PAPER = [[246, 247, 243], [238, 243, 233], [228, 238, 219], [213, 228, 200], [196, 217, 179]];
export const NIGHT = [[10, 14, 11], [12, 18, 14], [15, 23, 17], [18, 29, 21], [22, 36, 26]];
export function tint(f, W, H, levels, bands = PAPER) {
  const cw = 160, ch = Math.round(160 * H / W), cv = document.createElement("canvas");
  cv.width = cw; cv.height = ch;
  const ctx = cv.getContext("2d"), img = ctx.createImageData(cw, ch);
  for (let j = 0; j < ch; j++) for (let i = 0; i < cw; i++) {
    const v = f((i / cw) * W, (j / ch) * H);
    let b = 0; for (const lv of levels) if (v > lv) b++;
    const c = bands[Math.min(bands.length - 1, Math.floor(b / 2))];
    const o = (j * cw + i) * 4; img.data[o] = c[0]; img.data[o + 1] = c[1]; img.data[o + 2] = c[2]; img.data[o + 3] = 255;
  }
  ctx.putImageData(img, 0, 0);
  return cv.toDataURL();
}

export function place(run, W, H, region) {
  const r = rng(hash(run.key));
  const pts = run.pain.slice(0, 8);
  const weight = (p) => Math.log2(2 + (p.votes || 0) + (p.comments || 0));
  const maxW = Math.max(...pts.map(weight));
  const cols = region.cols, cellW = region.w / cols, cellH = region.h / Math.ceil(pts.length / cols);
  return pts.map((p, i) => {
    const cx = region.x + (i % cols + 0.5) * cellW + (r() - 0.5) * cellW * 0.25;
    const cy = region.y + (Math.floor(i / cols) + 0.5) * cellH + (r() - 0.5) * cellH * 0.25;
    return { p, i, x: cx, y: cy, s: Math.min(W, H) * (0.045 + 0.02 * r()), h: 0.6 + 0.6 * weight(p) / maxW };
  });
}

export function drawMap(svg, run, opts) {
  const { W, H, region, labels, seed } = opts;
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  svg.replaceChildren();
  const pts = run ? place(run, W, H, region) : [];
  const f = field(pts, W, H, seed);
  const levels = Array.from({ length: 16 }, (_, k) => 0.16 + k * 0.1);
  const img = document.createElementNS(NS, "image");
  img.setAttribute("href", tint(f, W, H, levels, opts.bands)); img.setAttribute("width", W); img.setAttribute("height", H); img.setAttribute("preserveAspectRatio", "none");
  svg.append(img);
  if (opts.grid !== false) for (let x = 0; x <= W; x += 200) { const l = document.createElementNS(NS, "line"); Object.entries({ x1: x, x2: x, y1: 0, y2: H, class: "grid-line" }).forEach(([k, v]) => l.setAttribute(k, v)); svg.append(l); }
  if (opts.grid !== false) for (let y = 0; y <= H; y += 200) { const l = document.createElementNS(NS, "line"); Object.entries({ x1: 0, x2: W, y1: y, y2: y, class: "grid-line" }).forEach(([k, v]) => l.setAttribute(k, v)); svg.append(l); }
  const g = document.createElementNS(NS, "g");
  for (const c of contours(f, W, H, opts.step || 12, levels)) {
    const p = document.createElementNS(NS, "path");
    p.setAttribute("d", c.d); p.setAttribute("class", c.li % 4 === 3 ? "contour index" : "contour");
    p.style.setProperty("--lv", c.li);
    g.append(p);
  }
  svg.append(g);
  requestAnimationFrame(() => g.querySelectorAll("path").forEach((p) => p.style.setProperty("--len", Math.ceil(p.getTotalLength()))));
  const marks = [];
  pts.forEach(({ p, i, x, y }) => {
    const m = document.createElementNS(NS, "g");
    m.setAttribute("class", "bm"); m.style.setProperty("--i", i); m.style.setProperty("--k", opts.k || W / 1000);
    m.innerHTML = `<path d="M${x} ${y - 11} L${x + 10} ${y + 7} L${x - 10} ${y + 7}Z"/><circle cx="${x}" cy="${y + 1.5}" r="2.6"/>` +
      `<text x="${x + 16}" y="${y + 4}">${i + 1}${labels ? ` <tspan class="src">${esc(NAMES[p.source] || p.source)} · #${esc(p.tag || "post")}</tspan>` : ""}</text>`;
    svg.append(m); marks.push({ m, x, y });
  });
  return marks;
}

