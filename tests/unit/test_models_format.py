from datetime import UTC, datetime

from demandscout.format import render
from demandscout.models import Item, RunResult, SourceStatus


def make_item(**kw):
    base = dict(
        title="Title",
        url="https://example.com/a",
        source="hackernews",
        via="api",
        fetched_at=datetime(2026, 12, 17, tzinfo=UTC),
    )
    base.update(kw)
    return Item(**base)


def test_render_compact_line():
    r = RunResult(
        items=[make_item(engagement={"points": 120, "comments": 30})],
        statuses=[SourceStatus(source="hackernews", status="ok", count=1)],
    )
    out = render(r)
    assert "**Title**" in out
    assert "hackernews" in out
    assert "120 points" in out
    assert "https://example.com/a" in out


def test_render_truncates_unicode():
    r = RunResult(items=[make_item(snippet="字" * 5000)], statuses=[])
    out = render(r)
    line = next(ln for ln in out.splitlines() if "字" in ln)
    snippet = line.split("字", 1)[0]  # prefix before snippet
    rendered = line[len(snippet):]
    rendered = rendered[: rendered.index("…") + 1]
    assert len(rendered) <= 201
    assert rendered.endswith("…")


def test_render_json_roundtrip():
    r = RunResult(
        items=[make_item(published=datetime(2026, 1, 1, tzinfo=UTC))],
        statuses=[SourceStatus(source="hackernews", status="ok", count=1, ms=12)],
        notes=["n"],
    )
    assert RunResult.model_validate_json(render(r, "json")) == r


def test_render_lists_statuses():
    r = RunResult(
        items=[],
        statuses=[
            SourceStatus(source="hackernews", status="ok", count=3),
            SourceStatus(source="x", status="needs_setup", message="Set X_BEARER_TOKEN"),
        ],
    )
    out = render(r)
    assert "Sources:" in out
    assert "hackernews: ok (3)" in out
    assert "x: needs_setup" in out
    assert "Set X_BEARER_TOKEN" in out


def test_render_sections():
    r = RunResult(
        items=[],
        statuses=[],
        sections={"Demand": [make_item(title="A")], "Competitors": [make_item(title="B")]},
    )
    out = render(r)
    assert out.index("## Demand") < out.index("## Competitors")
    assert out.index("**A**") < out.index("## Competitors") < out.index("**B**")


def test_status_only_report_has_no_empty_line():
    from demandscout.models import RunResult, SourceStatus

    r = RunResult(statuses=[SourceStatus(source="hn", status="ok", count=3)], notes=["29 sources"])
    out = render(r, title="Sources", status_only=True)
    assert "_No results._" not in out and "- hn: ok (3)" in out


def test_full_text_is_printed_whole():
    from demandscout.models import Item, RunResult

    body = "First paragraph. " * 40 + "\n\nSecond paragraph."
    item = Item(title="Post", url="https://e.com", source="x_md", via="api", snippet="short",
                extra={"full_text": body})
    out = render(RunResult(sections={"Post": [item]}))
    assert "Second paragraph." in out and out.count("First paragraph.") == 40


def test_no_repeated_text():
    from demandscout.models import Item, RunResult

    body = "Yes, you should request the receipts. " * 3
    reply = Item(title=body[:140], url="https://e.com/c", source="reddit_archive", via="api",
                 snippet=body.strip(), author="u/a")
    post = Item(title="Rental Receipts", url="https://e.com/p", source="reddit_archive",
                via="api", snippet="I moved out", extra={"full_text": "I moved out last April."})
    out = render(RunResult(sections={"Post": [post], "Replies": [reply]}))
    assert out.count("Yes, you should request") == 3  # once per sentence, not twice over
    assert out.count("I moved out") == 1
    assert "1. **Rental Receipts** (reddit_archive" in out
    assert "u/a" in out


def test_full_text_not_repeated_for_plain_posts():
    from demandscout.models import Item, RunResult

    text = "Wish there was a tool for tracking habits\nsecond line"
    post = Item(title=" ".join(text.split())[:140], url="https://x.com/a/status/1", source="x_md",
                via="api", snippet=" ".join(text.split()), extra={"full_text": text})
    out = render(RunResult(sections={"Post": [post]}))
    assert out.count("Wish there was a tool") == 1 and "second line" in out


def test_short_product_titles_stay_bold():
    from demandscout.models import Item, RunResult

    item = Item(title="Notion", url="https://notion.so", source="appstore", via="api",
                snippet="Notion is the connected workspace")
    assert "1. **Notion** — Notion is the connected workspace" in render(RunResult(items=[item]))
