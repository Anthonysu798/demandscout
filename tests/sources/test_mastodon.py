import json
from pathlib import Path

import respx

from demandscout.sources.mastodon import Mastodon
from tests.conftest import with_settings

FIX = Path(__file__).parent.parent / "fixtures" / "mastodon"
M = "https://mastodon.social"


def load(name):
    return json.loads((FIX / name).read_text())


@respx.mock
async def test_mastodon_trending(ctx):
    route = respx.get(f"{M}/api/v1/trends/statuses").respond(json=load("trends.json"))
    items = await Mastodon(ctx).trending(None, "day", 3)
    assert route.calls[0].request.url.params["limit"] == "8"
    assert len(items) == 3
    first = items[0]
    assert first.source == "mastodon" and first.url.startswith("https://mastodon.social/@")
    assert first.title and "<" not in first.snippet and len(first.title) <= 120
    assert first.engagement["likes"] > 0 and "comments" in first.engagement
    assert first.author and first.published is not None


@respx.mock
async def test_mastodon_search_joined_tag(ctx):
    route = respx.get(f"{M}/api/v1/timelines/tag/habittracker").respond(
        json=load("tag_habittracker.json")
    )
    items = await Mastodon(ctx).search("Habit Tracker!", 3)
    assert route.called and len(items) == 3
    assert all(i.title and i.url for i in items)


@respx.mock
async def test_mastodon_search_falls_back_to_words(ctx):
    respx.get(f"{M}/api/v1/timelines/tag/buildinpublicapps").respond(json=[])
    respx.get(f"{M}/api/v1/timelines/tag/buildinpublic").respond(json=load("tag.json"))
    apps = respx.get(f"{M}/api/v1/timelines/tag/apps").respond(json=[])
    items = await Mastodon(ctx).search("buildinpublic apps", 3)
    assert len(items) == 3
    assert not apps.called  # stops at the first hit


@respx.mock
async def test_mastodon_custom_instance(ctx):
    route = respx.get("https://fosstodon.org/api/v1/trends/statuses").respond(
        json=load("trends.json")
    )
    c = with_settings(ctx, mastodon_instance="https://fosstodon.org/")
    assert await Mastodon(c).trending(None, "day", 2)
    assert route.called


@respx.mock
async def test_mastodon_communities(ctx):
    respx.get(f"{M}/api/v1/tags/buildinpublic").respond(json=load("tagdef.json"))
    respx.get(f"{M}/api/v1/tags/buildinpublicapps").respond(404, json={"error": "nope"})
    respx.get(f"{M}/api/v1/tags/apps").respond(json={"name": "apps", "url": f"{M}/tags/apps",
                                                     "history": []})
    items = await Mastodon(ctx).communities("buildinpublic apps", 5)
    assert len(items) == 1
    assert items[0].url == "https://mastodon.social/tags/BuildInPublic"
    assert items[0].engagement["votes"] == 461
    assert items[0].title == "#BuildInPublic"


@respx.mock
async def test_mastodon_bad_payload(ctx):
    respx.get(f"{M}/api/v1/trends/statuses").respond(json={})
    assert await Mastodon(ctx).trending(None, "day", 3) == []
    respx.get(f"{M}/api/v1/timelines/tag/x1").respond(json=[{"id": "1"}])
    assert await Mastodon(ctx).search("x1", 3) == []


def test_candidate_tags_skip_generic_words():
    from demandscout.sources.mastodon import _candidate_tags

    tags = _candidate_tags("habit tracker for people with ADHD")
    assert "people" not in tags and "with" not in tags
    assert {"habit", "tracker", "adhd"} <= set(tags)


def test_candidate_tags_no_short_or_long_joins():
    from demandscout.sources.mastodon import _candidate_tags

    tags = _candidate_tags("pdf app for small landlords to track rent receipts and ledgers")
    assert "pdf" not in tags and "app" not in tags
    assert all(len(t) <= 30 for t in tags)
