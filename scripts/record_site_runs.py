"""Record real DemandScout runs for the landing page (site/src/data/runs.js).

Run from the repo root, with whatever keys and search provider you want reflected:

    DEMANDSCOUT_ENV_FILE=~/.config/demandscout/keys.env SEARXNG_URL=http://localhost:8888 \
        uv run python scripts/record_site_runs.py

Nothing is edited by hand: the page shows exactly what these commands returned.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import tempfile
from pathlib import Path

IDEAS = [
    ("ci", "a tool that turns flaky CI test failures into GitHub issues"),
    ("invoice", "invoicing for freelance designers"),
    ("adhd", "habit tracker for people with ADHD"),
]
# Sources that need a key or a search provider before they answer (README: "23 with zero setup").
NEEDS_SETUP = {"bluesky", "reddit", "x", "indiehackers", "x_web", "reddit_web", "googleplay", "chromestore"}
OUT = Path(__file__).resolve().parent.parent / "site" / "src" / "data" / "runs.js"


def cli(*args: str, env: dict[str, str] | None = None) -> dict:
    out = subprocess.run(["uv", "run", "demandscout", *args, "--json"], capture_output=True, text=True, check=True, env=env)
    return json.loads(out.stdout)


def trim(s: str | None, n: int) -> str:
    s = " ".join((s or "").replace("#", "").replace("*", "").split())
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + "…"


def pick(items: list[dict], n: int) -> list[dict]:
    out = []
    for it in items[:n]:
        eng, extra = it.get("engagement") or {}, it.get("extra") or {}
        row = {
            "title": trim(it["title"], 90), "url": it["url"], "source": it["source"],
            "tag": (it.get("tags") or [None])[0], "date": (it.get("published") or "")[:10] or None,
            "snippet": trim(it.get("snippet"), 140),
            "votes": int(eng.get("votes") or 0) or None, "comments": int(eng.get("comments") or 0) or None,
            "stars": extra.get("stars"), "price": extra.get("price"), "rating": extra.get("rating"),
        }
        out.append({k: v for k, v in row.items() if v not in (None, "")})
    return out


def main() -> None:
    env = dict(os.environ, DEMANDSCOUT_CACHE_DIR=tempfile.mkdtemp(prefix="ds-site-"))
    runs = []
    for key, idea in IDEAS:
        d = cli("validate", idea, "--max", "12", env=env)
        sec = d["sections"]
        runs.append({
            "key": key, "idea": idea,
            "counts": {k: len(v) for k, v in sec.items()},
            "pain": pick(sec["Pain points"], 8),
            "competitors": pick(sec["Competitors"], 5),
            "complaints": pick(sec["Complaints about competitors"], 3),
            "slowest_ms": max(s["ms"] for s in d["statuses"]),
            "sources_asked": len(d["statuses"]),
            "statuses": [{"id": s["source"], "status": s["status"], "ms": s["ms"], "count": s["count"]} for s in d["statuses"]],
        })
    sources = []
    for s in cli("sources", env=env)["statuses"]:
        parts = s["message"].split(" — ")
        via = parts[2].split(".")[0].replace("via ", "") if len(parts) > 2 else ""
        sources.append({"id": s["source"], "name": parts[0], "via": via, "setup": s["source"] in NEEDS_SETUP})
    stamp = dt.date.today().isoformat()
    OUT.write_text(
        f"// Real DemandScout runs, recorded {stamp}.\n// Regenerate with scripts/record_site_runs.py.\n"
        f"export const RUNS = {json.dumps(runs, ensure_ascii=False, indent=1)};\n"
        f"export const SOURCES = {json.dumps(sources, ensure_ascii=False, indent=1)};\n"
    )
    print(f"wrote {OUT} ({len(runs)} runs, {len(sources)} sources)")


if __name__ == "__main__":
    main()
