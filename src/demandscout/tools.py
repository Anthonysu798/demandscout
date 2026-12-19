"""The eight tools. Pure async functions over a Context; the MCP server and CLI wrap them."""

from __future__ import annotations

import asyncio
import dataclasses
import math
import re
import time
from collections.abc import Sequence
from urllib.parse import parse_qs, urlsplit

from .http import Blocked, RateLimited
from .models import Capability, Item, RunResult, SourceStatus, Window
from .pain import classify, excerpt, queries_for
from .registry import OP_CAPABILITY, Context, NeedsSetup, Source, all_sources, run
from .relevance import filter_relevant, keywords, relevance

TEXT_MAX = 200
MAX_ITEMS = 100
OP_VERB = {"trending": "show trending", "search": "search", "pain": "find pain points",
           "competitors": "list competitors", "communities": "list communities"}

DEFAULT_TRENDING = [
    "hackernews", "github", "producthunt", "huggingface", "devto", "appstore", "mastodon",
]
DISCUSSION_SOURCES = [
    "hackernews", "reddit", "reddit_web", "bluesky", "mastodon", "indiehackers", "x", "x_md", "x_web",
    "stackexchange",
]
LAUNCH_SOURCES = ["producthunt", "hackernews"]
PAIN_CANDIDATES = 20  # per source, before the phrase filter drops most of them

LAUNCH_DIRECTORIES = [
    ("Product Hunt", "https://www.producthunt.com/posts/new", "The biggest general launch site."),
    ("Show HN (Hacker News)", "https://news.ycombinator.com/showhn.html",
     "Developers and technical founders; post as 'Show HN: …'."),
    ("BetaList", "https://betalist.com/submit", "Early-stage startups looking for beta users."),
    ("Indie Hackers", "https://www.indiehackers.com/products", "Indie founders; share your build."),
    ("r/SideProject", "https://www.reddit.com/r/SideProject/", "Side projects; read the rules first."),
    ("Uneed", "https://www.uneed.best/submit-a-tool", "Daily launches of tools."),
    ("DevHunt", "https://devhunt.org", "Launches of developer tools."),
    ("Peerlist Launchpad", "https://peerlist.io/launchpad", "Weekly launches by makers."),
    ("SaaSHub", "https://www.saashub.com/submit", "Software directory and alternatives site."),
    ("AlternativeTo", "https://alternativeto.net/manage-item/", "List your app as an alternative."),
]

STATUS_RANK = {
    "ok": 0, "stale": 1, "empty": 2, "rate_limited": 3, "timeout": 4, "blocked": 5,
    "error": 6, "needs_setup": 7, "unchecked": 8,
}


def clean(text: str | None, field: str) -> str:
    text = " ".join((text or "").split())
    if not text:
        raise ValueError(f"{field} must not be empty")
    return text[:TEXT_MAX]


def bound(max_items: int) -> int:
    """Clamp a requested result count to 1..MAX_ITEMS."""
    return max(1, min(int(max_items), MAX_ITEMS))


def _with_region(ctx: Context, region: str | None) -> Context:
    if not region or not region.strip():
        return ctx
    return dataclasses.replace(
        ctx, settings=dataclasses.replace(ctx.settings, region=region.strip().lower()[:2])
    )


def _unsupported(srcs: Sequence[Source], names: Sequence[str] | None, op: str) -> list[str]:
    """A note for sources the caller named that can't do this operation."""
    if not names:
        return []
    cap = OP_CAPABILITY[op]
    missing = [s.name for s in srcs if cap not in s.capabilities]
    if not missing:
        return []
    return [f"{', '.join(missing)} can't {OP_VERB[op]}; the sources tool lists what each does."]


def _select(ctx: Context, names: Sequence[str] | None, default: Sequence[str] | None = None
            ) -> tuple[list[Source], list[str]]:
    wanted = list(names or default or [])
    srcs = all_sources(ctx, wanted or None)
    notes = []
    if names:
        unknown = sorted(set(n.strip().lower() for n in names) - {s.name for s in srcs})
        if unknown:
            notes.append(f"Unknown source(s): {', '.join(unknown)}. Use the sources tool to list them.")
    return srcs, notes


def _with_audience(idea: str, audience: str | None) -> str:
    if not audience or not audience.strip():
        return idea
    return clean(f"{idea} {clean(audience, 'audience')}", "idea")


def _per_source(max_items: int, srcs: Sequence[Source]) -> int:
    return max(5, math.ceil(max_items / max(1, len(srcs))))


def _unique(items: Sequence[Item]) -> list[Item]:
    seen: set[str] = set()
    return [i for i in items if not (i.url in seen or seen.add(i.url))]


def merge(results: Sequence[RunResult]) -> RunResult:
    """Combine runs: dedupe items by URL (first wins), keep each source's best status."""
    seen: set[str] = set()
    items: list[Item] = []
    for r in results:
        for it in r.items:
            if it.url not in seen:
                seen.add(it.url)
                items.append(it)
    best: dict[str, SourceStatus] = {}
    counts: dict[str, int] = {}
    for r in results:
        for s in r.statuses:
            counts[s.source] = counts.get(s.source, 0) + s.count
            cur = best.get(s.source)
            if cur is None or STATUS_RANK[s.status] < STATUS_RANK[cur.status]:
                best[s.source] = s
    statuses = [b.model_copy(update={"count": counts[n]}) for n, b in best.items()]
    notes = [n for r in results for n in r.notes]
    return RunResult(items=items, statuses=statuses, notes=list(dict.fromkeys(notes)))


async def trending(ctx: Context, sources: Sequence[str] | None = None, topic: str | None = None,
                   window: Window = "week", max_items: int = 20, region: str | None = None
                   ) -> RunResult:
    max_items = bound(max_items)
    ctx = _with_region(ctx, region)
    srcs, notes = _select(ctx, sources, None if sources else DEFAULT_TRENDING)
    notes += _unsupported(srcs, sources, "trending")
    topic = clean(topic, "topic") if topic and topic.strip() else None
    r = await run(ctx, srcs, "trending", limit=_per_source(max_items, srcs), topic=topic,
                  window=window)
    return r.model_copy(update={"items": _unique(r.items)[:max_items], "notes": notes})


async def search(ctx: Context, query: str, sources: Sequence[str] | None = None,
                 max_items: int = 20) -> RunResult:
    max_items = bound(max_items)
    query = clean(query, "query")
    srcs, notes = _select(ctx, sources)
    notes += _unsupported(srcs, sources, "search")
    r = await run(ctx, srcs, "search", limit=_per_source(max_items, srcs), query=query)
    items = _unique(filter_relevant(r.items, query))
    return r.model_copy(update={"items": items[:max_items], "notes": notes})


async def pain_points(ctx: Context, topic: str, sources: Sequence[str] | None = None,
                      max_items: int = 30) -> RunResult:
    max_items = bound(max_items)
    topic = clean(topic, "topic")
    srcs, notes = _select(ctx, sources)
    notes += _unsupported(srcs, sources, "pain")
    limit = _per_source(max_items, srcs)
    # Most candidates have no pain phrase and are dropped below, so free sources are asked
    # for more (one request either way); sources that charge per item read keep their share.
    free = [s for s in srcs if not s.paid_per_item]
    paid = [s for s in srcs if s.paid_per_item]
    wide = max(limit, PAIN_CANDIDATES)
    # Phrase searches need a short topic: long ideas match nothing on most forums.
    short = " ".join(keywords(topic, 3)) or topic
    # Phrase variants only go to sources that match phrases inside posts; search engines and
    # Stack Overflow get the plain topic (saves their tight quotas).
    direct = [s for s in srcs if s.phrase_queries and s.via != "search"]
    direct_free = [s for s in direct if not s.paid_per_item]
    direct_paid = [s for s in direct if s.paid_per_item]
    runs = await asyncio.gather(
        run(ctx, free, "pain", limit=wide, topic=short),
        run(ctx, paid, "pain", limit=limit, topic=short),
        *(run(ctx, direct_free, "pain", limit=wide, topic=q) for q in queries_for(short)),
        *(run(ctx, direct_paid, "pain", limit=limit, topic=q) for q in queries_for(short)),
    )
    merged = merge(runs)
    tagged = []
    for it in filter_relevant(merged.items, topic):
        kind = classify(f"{it.title} {it.snippet or ''}", it.engagement.get("rating"))
        if kind:
            snippet = excerpt(it.snippet) if it.snippet else None
            tagged.append(it.model_copy(update={"tags": [kind, *it.tags], "snippet": snippet}))
    # Most on-topic first: keywords in the title, then in title and text together.
    terms = keywords(topic)
    tagged.sort(key=lambda i: (-relevance(i.model_copy(update={"snippet": None}), terms),
                               -relevance(i, terms)))
    notes.append(
        f"{len(tagged)} of {len(merged.items)} results matched a pain-point phrase; "
        "each is tagged #wish, #looking_for, #would_pay, #alternative_to, #complaint or #low_review."
    )
    return merged.model_copy(update={"items": tagged[:max_items], "notes": notes})


async def competitors(ctx: Context, idea: str, max_items: int = 20) -> RunResult:
    max_items = bound(max_items)
    idea = clean(idea, "idea")
    srcs, notes = _select(ctx, None)
    r = await run(ctx, srcs, "competitors", limit=_per_source(max_items, srcs), idea=idea)
    items = _unique(filter_relevant(r.items, idea))
    return r.model_copy(update={"items": items[:max_items], "notes": notes})


COMPLAINT_SOURCES = ["reddit_web", "reddit", "hackernews", "indiehackers"]
COMPLAINT_KINDS = ("low_review", "complaint", "wish", "alternative_to")
_NAME_SPLIT = re.compile(r"\s+[-–—|:]\s+|:\s+|\s+\(|\s+(?:for|by|with)\s+", re.I)


def product_name(title: str) -> str:
    """The product's name from a listing title: 'Stessa: Smart Rental Manager' -> 'Stessa'."""
    name = _NAME_SPLIT.split(title.strip(), maxsplit=1)[0].strip()
    return name.rsplit("/", 1)[-1] if "/" in name and " " not in name else name


async def _store_reviews(ctx: Context, comps: list[Item], wait: float) -> list[tuple[Item, Item]]:
    apps = [c for c in comps if c.source == "appstore" and c.extra.get("app_id")][:3]
    store = next(iter(all_sources(ctx, ["appstore"])), None)
    if not apps or store is None or not hasattr(store, "reviews"):
        return []
    got = await asyncio.gather(
        *(asyncio.wait_for(store.reviews(a.extra["app_id"], 50), wait) for a in apps),
        return_exceptions=True,
    )
    return [(app, rv) for app, reviews in zip(apps, got, strict=True)
            if not isinstance(reviews, BaseException) for rv in reviews]


async def _discussions(ctx: Context, comps: list[Item], idea: str, limit: int
                       ) -> list[tuple[Item, Item]]:
    """Threads about the top two competitors by name ("<name> alternative")."""
    names: list[tuple[Item, str]] = []
    for c in comps:
        name = product_name(c.title)
        if len(name) >= 3 and name.lower() not in {n.lower() for _, n in names}:
            names.append((c, name))
        if len(names) == 2:
            break
    if not names:
        return []
    srcs = all_sources(ctx, COMPLAINT_SOURCES)
    runs = await asyncio.gather(
        *(run(ctx, srcs, "search", limit=limit, query=f'"{name}" alternative') for _, name in names)
    )
    pairs = []
    for (comp, name), r in zip(names, runs, strict=True):
        named = [it for it in r.items if name.lower() in f"{it.title} {it.snippet or ''}".lower()]
        # The thread must also be about the idea: names like "Momo" are common words.
        pairs += [(comp, it) for it in filter_relevant(named, idea, min_terms=1)]
    return pairs


async def _complaints(ctx: Context, comps: list[Item], idea: str, limit: int, timeout: float
                      ) -> list[Item]:
    """Complaints about the competitors: App Store reviews where Apple still serves them,
    and threads naming the competitor."""
    wait = max(0.5, min(timeout, ctx.settings.source_timeout))
    try:
        found = await asyncio.wait_for(
            asyncio.gather(_store_reviews(ctx, comps, wait), _discussions(ctx, comps, idea, 5)), wait
        )
    except TimeoutError:
        return []
    out = []
    for comp, it in found[0] + found[1]:
        kind = classify(f"{it.title} {it.snippet or ''}", it.engagement.get("rating"))
        if kind in COMPLAINT_KINDS:
            title = it.title if it.source != "appstore" else f"{comp.title}: {it.title}"
            snippet = excerpt(it.snippet) if it.snippet else None
            out.append(it.model_copy(update={"tags": [kind], "title": title, "snippet": snippet}))
    return _unique(out)[:limit]


async def validate_idea(ctx: Context, idea: str, audience: str | None = None,
                        region: str | None = None, max_items: int = 15) -> RunResult:
    max_items = bound(max_items)
    idea = clean(idea, "idea")
    ctx = _with_region(ctx, region)
    query = _with_audience(idea, audience)
    # Reviews of the top competitors start as soon as competitors answer, and must finish
    # within about a second of the overall budget.
    deadline = time.monotonic() + ctx.settings.budget + 1.0

    async def comps_and_complaints() -> tuple[RunResult, list[Item]]:
        comps = await competitors(ctx, idea, max_items=max_items)
        left = deadline - time.monotonic()
        return comps, await _complaints(ctx, comps.items, idea, max_items, left)

    demand, pains, (comps, complaints), launches = await asyncio.gather(
        search(ctx, query, max_items=max_items),
        pain_points(ctx, query, max_items=max_items),
        comps_and_complaints(),
        search(ctx, idea, sources=LAUNCH_SOURCES, max_items=max_items),
    )
    launch_items = [
        i for i in launches.items if i.source != "hackernews" or i.title.lower().startswith("show hn")
    ]
    sections = {
        "Demand": demand.items,
        "Pain points": pains.items,
        "Competitors": comps.items,
        "Complaints about competitors": complaints,
        "Launches": launch_items,
    }
    notes = [f"{name}: {len(items)} signals" for name, items in sections.items()]
    if audience:
        notes.append(f"Audience: {audience.strip()[:TEXT_MAX]}")
    notes.append(
        "Score this idea with the validate-idea rubric: demand 0–3, willingness to pay 0–3, "
        "competition gap 0–2, build effort 0–2; cite a link for every score."
    )
    merged = merge([demand, pains, comps, launches])
    return RunResult(sections=sections, statuses=merged.statuses, notes=notes)


async def find_users(ctx: Context, idea: str, audience: str | None = None,
                     max_items: int = 20) -> RunResult:
    started = time.monotonic()
    max_items = bound(max_items)
    idea = clean(idea, "idea")
    query = _with_audience(idea, audience)
    srcs, _ = _select(ctx, None)
    comms, talk = await asyncio.gather(
        run(ctx, srcs, "communities", limit=_per_source(max_items, srcs), idea=query),
        search(ctx, query, sources=DISCUSSION_SOURCES, max_items=max_items),
    )
    directories = [
        Item(title=name, url=url, snippet=why, source="reference", via="page",
             extra={"kind": "launch directory"})
        for name, url, why in LAUNCH_DIRECTORIES
    ]
    seen: set[str] = set()
    communities = []
    for item in comms.items:  # the same subreddit can come from several sources
        if item.title.lower() not in seen:
            seen.add(item.title.lower())
            communities.append(item)
    sections = {
        "Communities": communities[:max_items],
        "Active discussions": talk.items,
    }
    notes = ["Read each community's self-promotion rules before posting."]
    archive = next((s for s in srcs if s.name == "reddit_archive"), None)
    if archive is not None:
        left = started + ctx.settings.budget + 1.0 - time.monotonic()
        rules, more = await _posting_rules(ctx, archive, communities, max(1.0, left))
        if rules:
            sections["Posting rules"] = rules
        notes += more
    sections["Launch directories (reference list)"] = directories
    return RunResult(sections=sections, statuses=merge([comms, talk]).statuses, notes=notes)


RULES_SUBREDDITS = 3
RULES_PER_SUBREDDIT = 3
_PROMO_RULE = re.compile(
    r"promot|advertis|\bads?\b|spam|shill|self[- ]?post|survey|research|recruit|"
    r"\bsales?\b|\bsell|solicit|\bplug", re.I,
)


async def _posting_rules(ctx: Context, archive: Source, communities: list[Item],
                         time_left: float) -> tuple[list[Item], list[str]]:
    """Self-promotion rules of the top subreddits found, from the Reddit archive."""
    subs: list[str] = []
    for item in communities:
        name = item.title[2:] if item.title.startswith("r/") else None
        if name and name.lower() not in [s.lower() for s in subs]:
            subs.append(name)
    subs = subs[:RULES_SUBREDDITS]
    if not subs:
        return [], []
    try:
        found = await asyncio.wait_for(
            asyncio.gather(*(archive.rules(s) for s in subs), return_exceptions=True),  # type: ignore[attr-defined]
            min(ctx.settings.source_timeout, 6.0, time_left),
        )
    except TimeoutError:
        return [], ["Couldn't load subreddit posting rules in time; check each subreddit's "
                    "rules page."]
    items: list[Item] = []
    notes: list[str] = []
    for sub, rules in zip(subs, found, strict=True):
        if isinstance(rules, BaseException):
            _, why = _failure(archive, rules, "timed out")
            notes.append(f"Couldn't load the posting rules of r/{sub} ({why}); check its rules page.")
            continue
        url = f"https://www.reddit.com/r/{sub}/about/rules/"
        named = [(n, d) for n, d in rules if _PROMO_RULE.search(n)]
        promo = named + [(n, d) for n, d in rules
                         if (n, d) not in named and _PROMO_RULE.search(d)]
        if not promo and rules:
            items.append(Item(title=f"r/{sub}: no self-promotion rule listed", url=url,
                              snippet="Still read the rules and the sidebar before posting.",
                              source=archive.name, via=archive.via))
        for name, desc in promo[:RULES_PER_SUBREDDIT]:
            items.append(Item(title=f"r/{sub}: {name}", url=url, snippet=desc[:400] or None,
                              source=archive.name, via=archive.via))
    return items, notes


def _failure(src: Source, exc: BaseException, timeout_msg: str) -> tuple[str, str | None]:
    """A source's exception as a (status, message) pair; never raised to the caller."""
    if isinstance(exc, NeedsSetup):
        return "needs_setup", str(exc) or src.setup_hint
    if isinstance(exc, TimeoutError):
        return "timeout", timeout_msg
    if isinstance(exc, RateLimited):
        return "rate_limited", str(exc)
    if isinstance(exc, Blocked):
        return "blocked", str(exc)
    return "error", f"{type(exc).__name__}: {exc}"[:160]


async def _health(ctx: Context, src: Source) -> SourceStatus:
    started = time.monotonic()
    try:
        n = await asyncio.wait_for(src.health(), ctx.settings.source_timeout * 2)
        status = "ok" if n else "empty"
        msg = None
    except Exception as exc:  # noqa: BLE001 - reported, never raised
        n = 0
        status, msg = _failure(src, exc, "health check timed out")
    return SourceStatus(source=src.name, status=status, count=n,
                        ms=int((time.monotonic() - started) * 1000), message=msg)


def _describe(src: Source) -> str:
    caps = ", ".join(c.value for c in Capability if c in src.capabilities)
    return f"{src.title} — {caps} — via {src.via}"


async def sources_status(ctx: Context, check: bool = False, max_items: int = MAX_ITEMS
                         ) -> RunResult:
    srcs = all_sources(ctx)
    configured = [s for s in srcs if s.configured()]
    checked: dict[str, SourceStatus] = {}
    if check:
        results = await asyncio.gather(*(_health(ctx, s) for s in configured))
        ctx.store.record_health(list(results))
        checked = {r.source: r for r in results}
    last = ctx.store.last_health()
    statuses = []
    for s in srcs:
        if not s.configured():
            statuses.append(SourceStatus(source=s.name, status="needs_setup",
                                         message=f"{_describe(s)}. {s.setup_hint or ''}".strip()))
        elif s.name in checked or s.name in last:
            st = checked.get(s.name) or last[s.name]
            msg = _describe(s) + (f". {st.message}" if st.message else "")
            statuses.append(st.model_copy(update={"message": msg}))
        else:
            statuses.append(SourceStatus(source=s.name, status="unchecked", message=_describe(s)))
    notes = [
        f"{len(srcs)} sources; {len(configured)} ready to use, "
        f"{len(srcs) - len(configured)} need a key or setup.",
    ]
    if not check:
        notes.append("Call with check=true to test every source live.")
    return RunResult(statuses=statuses[:bound(max_items)], notes=notes)


_X_STATUS = re.compile(r"^/(?:(i)/web|([A-Za-z0-9_]{1,15}))/status(?:es)?/(\d+)")
_REDDIT_POST = re.compile(
    r"^/(?:(?:r|u|user)/[^/]+/)?comments/([a-z0-9]{3,12})(?:/|$)", re.I)
_REDDIT_HOSTS = {"reddit.com", "old.reddit.com", "new.reddit.com", "np.reddit.com",
                 "sh.reddit.com", "amp.reddit.com"}
READ_FETCH_TIMEOUT = 15.0
READ_HOSTS_NOTE = ("read supports links to X posts, Reddit posts and Hacker News items, "
                   "for example https://x.com/<user>/status/<id>.")


def _readers(ctx: Context, url: str) -> list[tuple[Source, tuple]]:
    """The sources that can read this link, best first, with their arguments."""
    from .sources.arcticshift import RedditArchive
    from .sources.hackernews import HackerNews
    from .sources.reddit import Reddit
    from .sources.xmd import XMd

    try:
        parts = urlsplit(url if "://" in url else f"https://{url}")
        host = (parts.hostname or "").lower()
    except ValueError:  # not a URL at all, e.g. "https://[abc"
        return []
    for prefix in ("www.", "mobile.", "m."):
        host = host.removeprefix(prefix)
    if host in ("x.com", "twitter.com") and (m := _X_STATUS.match(parts.path)):
        return [(XMd(ctx), (m.group(1) or m.group(2), m.group(3)))]
    post_id = None
    if host in _REDDIT_HOSTS and (m := _REDDIT_POST.search(parts.path)):
        post_id = m.group(1)
    elif host == "redd.it" and re.fullmatch(r"/[a-z0-9]{3,12}/?", parts.path, re.I):
        post_id = parts.path.strip("/")
    if post_id:
        official = Reddit(ctx)
        archive = RedditArchive(ctx)
        chain = [official, archive] if official.configured() else [archive]
        return [(s, (post_id.lower(),)) for s in chain]
    if host == "news.ycombinator.com":
        ids = parse_qs(parts.query).get("id")
        if ids and ids[0].isdigit():
            return [(HackerNews(ctx), (ids[0],))]
    return []


def _read_budget(ctx: Context) -> float:
    # one link, not a fan-out: big threads (Hacker News items, Reddit trees) can take a while
    return max(ctx.settings.budget * 2.5, READ_FETCH_TIMEOUT + 2)


def _cached_read(ctx: Context, key: str, fresh_only: bool) -> tuple[Item, list[Item]] | None:
    hit = ctx.store.get(key)
    if hit is None or (fresh_only and not hit[1]):
        return None
    try:
        return (Item.model_validate(hit[0]["post"]),
                [Item.model_validate(i) for i in hit[0]["replies"]])
    except (KeyError, TypeError, ValueError):
        return None  # unreadable entry: treat as a miss


async def read(ctx: Context, url: str, max_items: int = 20) -> RunResult:
    """One X, Reddit or Hacker News post in full, with its replies or comments."""
    max_items = bound(max_items)
    url = clean(url, "url")
    readers = _readers(ctx, url)
    if not readers:
        return RunResult(notes=[READ_HOSTS_NOTE])
    # keyed by what is read, not by the link's spelling (tracking params, twitter.com…)
    key = f"read:{readers[-1][0].name}:{'/'.join(readers[-1][1])}:{max_items}"
    hit = _cached_read(ctx, key, fresh_only=True)
    if hit:
        return RunResult(sections={"Post": [hit[0]], "Replies": hit[1]},
                         statuses=[SourceStatus(source=hit[0].source, status="ok",
                                                count=1 + len(hit[1]))])
    statuses: list[SourceStatus] = []
    for src, args in readers:
        started = time.monotonic()
        method = src.read if hasattr(src, "read") else src.thread  # type: ignore[attr-defined]
        try:
            post, replies = await asyncio.wait_for(method(*args, max_items), _read_budget(ctx))
        except Exception as exc:  # noqa: BLE001 - reported as a status, next reader tried
            status, msg = _failure(src, exc, f"no answer within {_read_budget(ctx):g}s")
            statuses.append(SourceStatus(source=src.name, status=status, message=msg,
                                         ms=int((time.monotonic() - started) * 1000)))
            continue
        notes = []
        if replies is None:  # the post loaded, its replies didn't: say so, don't cache
            replies = []
            notes.append("Replies couldn't be loaded right now; try again in a minute.")
        else:
            ctx.store.set(key, {"post": post.model_dump(mode="json"),
                                "replies": [r.model_dump(mode="json") for r in replies]},
                          src.ttl)
        statuses.append(SourceStatus(source=src.name, status="ok", count=1 + len(replies),
                                     ms=int((time.monotonic() - started) * 1000)))
        return RunResult(sections={"Post": [post], "Replies": replies}, statuses=statuses,
                         notes=notes)
    stale = _cached_read(ctx, key, fresh_only=False)
    if stale:
        statuses.append(SourceStatus(source=stale[0].source, status="stale",
                                     count=1 + len(stale[1]),
                                     message="live fetch failed; showing an earlier copy"))
        return RunResult(sections={"Post": [stale[0]], "Replies": stale[1]}, statuses=statuses)
    return RunResult(statuses=statuses, notes=["Couldn't read this link right now; see Sources."])
