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


async def test_search_drops_off_topic(ctx, monkeypatch):
    from tests.unit.fakes import FakeForum

    class Noisy(FakeForum):
        name = "noisy"

        async def search(self, query, limit):
            return [self._it("Asa: Calendar", "n1", "A calm calendar for iCloud"),
                    self._it("Rent ledger for landlords", "n2")]

    monkeypatch.setattr(sources_pkg, "SOURCE_CLASSES", [Noisy])
    r = await tools.search(ctx, "rent ledger for small landlords")
    assert [i.title for i in r.items] == ["Rent ledger for landlords"]


async def test_pain_points_uses_keywords(ctx, monkeypatch):
    from tests.unit.fakes import FakeForum

    seen = []

    class Rec(FakeForum):
        name = "rec"

        async def pain(self, topic, limit):
            seen.append(topic)
            return []

    monkeypatch.setattr(sources_pkg, "SOURCE_CLASSES", [Rec])
    await tools.pain_points(ctx, "rent receipts and a rent ledger for small Ontario landlords")
    assert "rent receipts ledger" in seen
    assert all(len(t) < 60 for t in seen)


async def test_competitors_deduped(ctx, monkeypatch):
    from tests.unit.fakes import FakeForum

    class Dupes(FakeForum):
        name = "dupes"

        async def competitors(self, idea, limit):
            return [self._it("Rent Ledger", "same", "rent ledger app"),
                    self._it("Rent Ledger", "same", "rent ledger app, newer snippet")]

    monkeypatch.setattr(sources_pkg, "SOURCE_CLASSES", [Dupes])
    r = await tools.competitors(ctx, "rent ledger")
    assert len(r.items) == 1


async def test_pain_points_non_latin_topic_not_empty(ctx, monkeypatch):
    from tests.unit.fakes import FakeForum

    seen = []

    class Rec(FakeForum):
        name = "rec"

        async def pain(self, topic, limit):
            seen.append(topic)
            return []

    monkeypatch.setattr(sources_pkg, "SOURCE_CLASSES", [Rec])
    await tools.pain_points(ctx, "记账应用")
    assert seen and all("记账应用" in t for t in seen)


@pytest.mark.parametrize("asked, got", [(-3, 1), (0, 1), (2, 2)])
async def test_max_items_bounded_low(ctx, asked, got):
    r = await tools.search(ctx, "habit tracker", sources=["fakeforum"], max_items=asked)
    assert len(r.items) == got


def test_max_items_bounded_high():
    assert tools.bound(10_000) == tools.MAX_ITEMS == 100
    assert tools.bound(-1) == 1


async def test_find_users_clips_combined_query(ctx, monkeypatch):
    seen = []

    class Rec(FakeForum):
        name = "rec"

        async def communities(self, idea, limit):
            seen.append(idea)
            return []

    monkeypatch.setattr(sources_pkg, "SOURCE_CLASSES", [Rec])
    await tools.find_users(ctx, "tip pool calculator " * 15, audience="restaurant staff " * 20)
    assert seen and all(len(q) <= tools.TEXT_MAX for q in seen)


async def test_named_source_without_capability_is_noted(ctx, monkeypatch):
    from demandscout.models import Capability

    class OnlyTrend(FakeForum):
        name = "onlytrend"
        capabilities = frozenset({Capability.TRENDING})

    monkeypatch.setattr(sources_pkg, "SOURCE_CLASSES", [OnlyTrend, FakeForum])
    r = await tools.search(ctx, "habit tracker", sources=["onlytrend", "fakeforum"])
    assert any("onlytrend" in n and "search" in n for n in r.notes)


async def test_trending_region(ctx, monkeypatch):
    seen = []

    class Rec(FakeForum):
        name = "rec"

        async def trending(self, topic, window, limit):
            seen.append(self.settings.region)
            return []

    monkeypatch.setattr(sources_pkg, "SOURCE_CLASSES", [Rec])
    await tools.trending(ctx, sources=["rec"], region="GB")
    assert seen == ["gb"]


async def test_sources_status_max_items(ctx):
    r = await tools.sources_status(ctx, max_items=1)
    assert len(r.statuses) == 1


async def test_validate_idea_stays_near_budget(ctx, monkeypatch):
    import asyncio
    import time

    from tests.conftest import with_settings

    class SlowReviews(FakeForum):
        name = "appstore"

        async def competitors(self, idea, limit):
            return [self._it("Rent Receipts Pro", "a1", "rent receipts app", extra={"app_id": "1"})]

        async def reviews(self, app_id, limit):
            await asyncio.sleep(4)
            return []

    monkeypatch.setattr(sources_pkg, "SOURCE_CLASSES", [SlowReviews])
    c = with_settings(ctx, source_timeout=5.0, budget=1.0)
    t = time.monotonic()
    r = await tools.validate_idea(c, "rent receipts")
    assert time.monotonic() - t < 2.5
    assert r.sections["Competitors"]


async def test_pain_points_search_route_called_once(ctx, monkeypatch):
    calls = []

    class Routed(FakeForum):
        name = "routed"
        via = "search"

        async def pain(self, topic, limit):
            calls.append(topic)
            return []

    monkeypatch.setattr(sources_pkg, "SOURCE_CLASSES", [Routed, FakeForum])
    await tools.pain_points(ctx, "rent ledger")
    assert calls == ["rent ledger"]


async def test_pain_points_need_two_idea_keywords(ctx, monkeypatch):
    class Mixed(FakeForum):
        name = "mixed"

        async def pain(self, topic, limit):
            return [
                self._it("Why do I have to tip Walmart delivery? Is there an app", "w"),
                self._it("Is there an app to split the tip pool among restaurant staff?", "r"),
            ]

    monkeypatch.setattr(sources_pkg, "SOURCE_CLASSES", [Mixed])
    r = await tools.pain_points(ctx, "tip pool calculator for restaurant staff")
    assert [i.url.rsplit("/", 1)[-1] for i in r.items] == ["r"]


async def test_pain_points_snippet_shows_the_phrase(ctx, monkeypatch):
    long = "Unrelated opening. " * 30 + "I wish there was a habit tracker for ADHD brains."

    class Long(FakeForum):
        name = "long"

        async def pain(self, topic, limit):
            return [self._it("Ask HN: something else", "l", long)]

    monkeypatch.setattr(sources_pkg, "SOURCE_CLASSES", [Long])
    r = await tools.pain_points(ctx, "habit tracker for ADHD")
    assert "I wish there was" in r.items[0].snippet


async def test_complaints_about_named_competitors(ctx, monkeypatch):
    class Market(FakeForum):
        name = "reddit_web"

        async def competitors(self, idea, limit):
            return [self._it("Stessa: Smart Rental Manager", "c1", "rent ledger for landlords")]

        async def search(self, query, limit):
            if "Stessa" in query:
                return [self._it("Looking for an alternative to Stessa", "a1",
                                 "Stessa got too expensive for my rent ledger"),
                        self._it("Stessa tips", "a2", "how I use tags"),
                        self._it("Alternative to Stessa the singer?", "a3", "music I like")]
            return []

        async def pain(self, topic, limit):
            return []

    monkeypatch.setattr(sources_pkg, "SOURCE_CLASSES", [Market])
    r = await tools.validate_idea(ctx, "rent ledger for landlords")
    got = r.sections["Complaints about competitors"]
    assert [i.title for i in got] == ["Looking for an alternative to Stessa"]
    assert got[0].tags[0] == "alternative_to"


def test_product_name():
    assert tools.product_name("Stessa: Smart Rental Manager") == "Stessa"
    assert tools.product_name("Rent Ledger - Apps on Google Play") == "Rent Ledger"
    assert tools.product_name("jp1337/momo") == "momo"
    assert tools.product_name("TurboTenant for Renters") == "TurboTenant"
    assert tools.product_name("Notes by Acme") == "Notes"


async def test_pain_phrase_variants_only_for_phrase_sources(ctx, monkeypatch):
    calls = []

    class Plain(FakeForum):
        name = "plain"
        phrase_queries = False

        async def pain(self, topic, limit):
            calls.append(topic)
            return []

    monkeypatch.setattr(sources_pkg, "SOURCE_CLASSES", [Plain, FakeForum])
    await tools.pain_points(ctx, "rent ledger")
    assert calls == ["rent ledger"]


def _archive(rules_by_sub, delay=0.0):
    import asyncio

    from demandscout.sources.arcticshift import RedditArchive

    class FakeArchive(RedditArchive):
        async def communities(self, idea, limit):
            return [self.item(title=f"r/{n}", url=f"https://www.reddit.com/r/{n}/")
                    for n in rules_by_sub]

        async def rules(self, subreddit):
            await asyncio.sleep(delay)
            return rules_by_sub.get(subreddit, [])

    return FakeArchive


async def test_find_users_posting_rules(ctx, monkeypatch):
    rules = {
        "SaaS": [("Submission Guidelines", "Use flair."),
                 ("No Direct Sales Or Non-Productive Self-Promotion", "Don't pitch.")],
        "ADHD": [("Be Civil", "Be nice."), ("No Advertising/Self-Promotion", "No ads."),
                 ("AMAs and Research Recruitment Require Approval", "Ask mods first.")],
        "Cats": [("Only cats", "Cats.")],
        "Dogs": [("No spam", "Never.")],
    }
    monkeypatch.setattr(sources_pkg, "SOURCE_CLASSES", [_archive(rules)])
    r = await tools.find_users(ctx, "habit tracker")
    got = [(i.title, i.url) for i in r.sections["Posting rules"]]
    assert ("r/SaaS: No Direct Sales Or Non-Productive Self-Promotion",
            "https://www.reddit.com/r/SaaS/about/rules/") in got
    assert any(t == "r/ADHD: No Advertising/Self-Promotion" for t, _ in got)
    assert any(t.startswith("r/ADHD: AMAs and Research Recruitment") for t, _ in got)
    assert not any("Be Civil" in t or "Submission Guidelines" in t for t, _ in got)
    # only the first 3 subreddits are checked; one without promo rules says so
    assert not any(t.startswith("r/Dogs") for t, _ in got)
    assert any(t == "r/Cats: no self-promotion rule listed" for t, _ in got)


async def test_find_users_rules_are_time_bounded(ctx, monkeypatch):
    monkeypatch.setattr(sources_pkg, "SOURCE_CLASSES",
                        [FakeForum, _archive({"SaaS": [("No spam", "x")]}, delay=30)])
    r = await tools.find_users(ctx, "habit tracker")
    assert "Posting rules" not in r.sections
    assert any("posting rules" in n.lower() for n in r.notes)


async def test_find_users_merges_duplicate_communities(ctx, monkeypatch):
    class Twin(FakeForum):
        name = "twin"

        async def communities(self, idea, limit):
            return [self._it("r/Landlord", "t1")]

    monkeypatch.setattr(sources_pkg, "SOURCE_CLASSES", [FakeForum, Twin])
    r = await tools.find_users(ctx, "rent ledger")
    titles = [i.title.lower() for i in r.sections["Communities"]]
    assert titles.count("r/landlord") == 1


async def test_posting_rules_prefer_promotion_rules(ctx, monkeypatch):
    rules = {"ontario": [
        ("Do not editorialize titles", "All posts about a news article must link to it."),
        ("Be Helpful", "Give constructive feedback to people asking."),
        ("Low Quality Content May Be Removed", "Advertising of any kind will be removed."),
        ("No Shilling", "Do not promote your business."),
    ]}
    monkeypatch.setattr(sources_pkg, "SOURCE_CLASSES", [_archive(rules)])
    r = await tools.find_users(ctx, "rent receipts")
    assert [i.title for i in r.sections["Posting rules"]] == [
        "r/ontario: No Shilling", "r/ontario: Low Quality Content May Be Removed"]


async def test_posting_rules_failures_are_noted(ctx, monkeypatch):
    from demandscout.http import RateLimited

    Arch = _archive({"SaaS": [], "ADHD": []})

    async def boom(self, subreddit):
        raise RateLimited("archive busy")

    monkeypatch.setattr(Arch, "rules", boom)
    monkeypatch.setattr(sources_pkg, "SOURCE_CLASSES", [Arch])
    r = await tools.find_users(ctx, "habit tracker")
    assert any("r/SaaS" in n and "archive busy" in n for n in r.notes)


async def test_pain_points_asks_free_sources_for_more_candidates(ctx, monkeypatch):
    # Most candidates lack a pain phrase and get dropped, so free sources are asked for more;
    # a source that charges per item read keeps the normal share.
    limits = {}

    class Free(FakeForum):
        name = "free"
        phrase_queries = False

        async def pain(self, topic, limit):
            limits["free"] = limit
            return []

    class Paid(FakeForum):
        name = "paid"
        phrase_queries = False
        paid_per_item = True

        async def pain(self, topic, limit):
            limits["paid"] = limit
            return []

    monkeypatch.setattr(sources_pkg, "SOURCE_CLASSES", [Free, Paid])
    await tools.pain_points(ctx, "rent ledger", max_items=10)
    assert limits == {"free": tools.PAIN_CANDIDATES, "paid": 5}
    assert tools.PAIN_CANDIDATES == 20


async def test_pain_points_rank_title_matches_first(ctx, monkeypatch):
    from demandscout.models import Item

    class Mixed(FakeForum):
        name = "mixed"
        phrase_queries = False

        async def pain(self, topic, limit):
            mk = lambda t, s: Item(title=t, url=f"https://x.test/{abs(hash(t))}", source="mixed",  # noqa: E731
                                   via="api", snippet=s)
            return [
                mk("[Feature] Forgejo integration", "Needs ci and test support for flaky runs"),
                mk("How do you detect flaky tests in CI?", "We rerun everything"),
            ]

    monkeypatch.setattr(sources_pkg, "SOURCE_CLASSES", [Mixed])
    r = await tools.pain_points(ctx, "flaky ci test")
    assert [i.title for i in r.items] == [
        "How do you detect flaky tests in CI?", "[Feature] Forgejo integration"]
