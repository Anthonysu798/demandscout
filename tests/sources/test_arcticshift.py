import json
from pathlib import Path

import pytest
import respx

from demandscout.http import RateLimited
from demandscout.models import Capability
from demandscout.sources.arcticshift import API, RedditArchive

FIX = Path(__file__).parent.parent / "fixtures" / "arcticshift"


def load(name):
    return json.loads((FIX / name).read_text())


@respx.mock
async def test_archive_communities_rank_public_subreddits(ctx):
    route = respx.get(f"{API}/subreddits/search").respond(json=load("subreddits_landlord.json"))
    items = await RedditArchive(ctx).communities("rent ledger for landlords", 5)
    prefixes = [c.request.url.params["subreddit_prefix"] for c in route.calls]
    assert "landlords" in prefixes or "landlord" in prefixes
    names = [i.title for i in items]
    # public and on topic only (restricted, dark and unrelated subreddits dropped), biggest first
    assert names[0] == "r/Landlord" and "r/LandlordGo" not in names
    assert "r/landlords" not in names and "r/LandlordAdvice" not in names
    first = items[0]
    assert first.url == "https://www.reddit.com/r/Landlord/"
    assert first.engagement["members"] == 215504 and first.source == "reddit_archive"
    assert first.snippet.startswith("Welcome to /r/Landlord")


@respx.mock
async def test_archive_skips_nsfw(ctx):
    data = load("subreddits_landlord.json")
    data["data"][0]["over18"] = True
    respx.get(f"{API}/subreddits/search").respond(json=data)
    items = await RedditArchive(ctx).communities("landlord", 5)
    assert "r/Landlord" not in [i.title for i in items]


@respx.mock
async def test_archive_overloaded_is_rate_limited(ctx):
    respx.get(f"{API}/subreddits/search").respond(
        json={"data": None, "error": "Timeout. Maybe slow down a bit"})
    with pytest.raises(RateLimited, match="Arctic Shift"):
        await RedditArchive(ctx).communities("landlord", 5)


@respx.mock
async def test_archive_rules(ctx):
    route = respx.get(f"{API}/subreddits/rules").respond(json=load("rules_saas.json"))
    rules = await RedditArchive(ctx).rules("SaaS")
    assert route.calls[0].request.url.params["subreddits"] == "SaaS"
    assert rules[1][0] == "No Direct Sales Or Non-Productive Self-Promotion"
    assert all(isinstance(name, str) and isinstance(text, str) for name, text in rules)


@respx.mock
async def test_archive_rules_unknown_subreddit(ctx):
    respx.get(f"{API}/subreddits/rules").respond(json={"data": []})
    assert await RedditArchive(ctx).rules("nope") == []


@respx.mock
async def test_archive_thread(ctx):
    respx.get(f"{API}/posts/ids").respond(json=load("post.json"))
    tree = respx.get(f"{API}/comments/tree").respond(json=load("tree.json"))
    post, comments = await RedditArchive(ctx).thread("154a9rm", 5)
    assert tree.calls[0].request.url.params["link_id"] == "t3_154a9rm"
    assert post.title == "Rental Receipts" and post.author == "u/Excellent_Aspect3927"
    assert post.url == "https://www.reddit.com/r/OntarioLandlord/comments/154a9rm/rental_receipts/"
    assert post.extra["full_text"].startswith("I moved out from a rental last April")
    assert post.engagement == {"votes": 3, "comments": 8}
    assert len(comments) == 5  # top-level comments first, then nested replies
    assert comments[0].author == "u/eggplantsrin" and comments[0].snippet.startswith("Yes, you should")
    assert comments[0].extra["depth"] == 0
    assert any(c.extra["depth"] >= 1 for c in comments)


async def test_archive_capabilities(ctx):
    src = RedditArchive(ctx)
    assert src.capabilities == frozenset({Capability.COMMUNITY}) and src.configured()


@respx.mock
async def test_archive_communities_must_be_on_topic(ctx):
    subs = [
        {"display_name": "tipofmytongue", "subscribers": 2_000_000, "over18": False,
         "subreddit_type": "public", "public_description": "Things on the tip of your tongue"},
        {"display_name": "Restaurant", "subscribers": 50_000, "over18": False,
         "subreddit_type": "public", "public_description": "For people in the industry"},
        {"display_name": "restaurantowners", "subscribers": 40_000, "over18": False,
         "subreddit_type": "public", "public_description": "Owners talk restaurant staff and tips"},
        {"display_name": "restaurantmemes", "subscribers": 90_000, "over18": False,
         "subreddit_type": "public", "public_description": "Memes"},
    ]
    route = respx.get(f"{API}/subreddits/search").respond(json={"data": subs})
    items = await RedditArchive(ctx).communities("tip pool calculator for restaurant staff", 5)
    assert "tip" not in [c.request.url.params["subreddit_prefix"] for c in route.calls]
    assert [i.title for i in items] == ["r/Restaurant", "r/restaurantowners"]


@respx.mock
async def test_archive_thread_comments_failure_is_none(ctx):
    respx.get(f"{API}/posts/ids").respond(json=load("post.json"))
    respx.get(f"{API}/comments/tree").respond(json={"data": None, "error": "Timeout. Maybe slow down a bit"})
    post, comments = await RedditArchive(ctx).thread("154a9rm", 5)
    assert post.title == "Rental Receipts" and comments is None
