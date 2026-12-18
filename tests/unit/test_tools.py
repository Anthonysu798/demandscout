import pytest

from demandscout import sources as sources_pkg
from demandscout import tools
from tests.unit.fakes import FakeDown, FakeForum, FakeKeyed


@pytest.fixture(autouse=True)
def fake_registry(monkeypatch):
    monkeypatch.setattr(sources_pkg, "SOURCE_CLASSES", [FakeForum, FakeDown, FakeKeyed])


async def test_search_merges_and_reports(ctx):
    r = await tools.search(ctx, "habit tracker")
    assert len(r.items) == 3
    st = {s.source: s.status for s in r.statuses}
    assert st == {"fakeforum": "ok", "fakedown": "error", "fakekeyed": "needs_setup"}


async def test_search_max_items(ctx):
    r = await tools.trending(ctx, sources=["fakeforum"], max_items=4)
    assert len(r.items) == 4


async def test_pain_points_drops_unclassified(ctx):
    r = await tools.pain_points(ctx, "invoicing")
    assert {i.tags[0] for i in r.items} == {"wish", "looking_for"}
    assert all("dark mode" not in (i.snippet or "") for i in r.items)
    assert len({i.url for i in r.items}) == len(r.items)  # deduped across phrase queries


async def test_validate_idea_sections(ctx):
    r = await tools.validate_idea(ctx, "rent receipts for landlords")
    assert list(r.sections) == [
        "Demand", "Pain points", "Competitors", "Complaints about competitors", "Launches",
    ]
    assert r.sections["Competitors"][0].extra["price"] == "$5"
    assert any("rubric" in n for n in r.notes)


async def test_find_users_sections(ctx):
    r = await tools.find_users(ctx, "tip pool calculator")
    assert list(r.sections) == [
        "Communities", "Active discussions", "Launch directories (reference list)",
    ]
    assert r.sections["Communities"][0].title == "r/landlord"
    assert len(r.sections["Launch directories (reference list)"]) >= 5


async def test_competitors(ctx):
    r = await tools.competitors(ctx, "habit tracker")
    assert [i.title for i in r.items] == ["Rival 0", "Rival 1"]


async def test_sources_status(ctx):
    r = await tools.sources_status(ctx)
    st = {s.source: s.status for s in r.statuses}
    assert st["fakekeyed"] == "needs_setup"
    assert st["fakeforum"] == "unchecked"


async def test_sources_status_check(ctx):
    r = await tools.sources_status(ctx, check=True)
    st = {s.source: s.status for s in r.statuses}
    assert st == {"fakeforum": "ok", "fakedown": "error", "fakekeyed": "needs_setup"}
    assert ctx.store.last_health()["fakeforum"].status == "ok"


async def test_empty_query_rejected(ctx):
    with pytest.raises(ValueError, match="query must not be empty"):
        await tools.search(ctx, "   ")


async def test_long_idea_clipped():
    assert len(tools.clean("y" * 500, "idea")) == 200


async def test_unknown_source_name(ctx):
    r = await tools.search(ctx, "q", sources=["nope"])
    assert r.items == []
    assert any("Unknown source" in n for n in r.notes)


async def test_health_rate_limited_is_not_error(ctx, monkeypatch):
    from demandscout.http import RateLimited
    from tests.unit.fakes import FakeForum

    class Limited(FakeForum):
        name = "limited"

        async def health(self):
            raise RateLimited("api.test kept answering 429")

    monkeypatch.setattr(sources_pkg, "SOURCE_CLASSES", [Limited])
    r = await tools.sources_status(ctx, check=True)
    assert r.statuses[0].status == "rate_limited"
