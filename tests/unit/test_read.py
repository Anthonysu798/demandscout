import pytest

from demandscout import tools
from demandscout.http import RateLimited
from demandscout.models import Item
from demandscout.sources.arcticshift import RedditArchive
from demandscout.sources.hackernews import HackerNews
from demandscout.sources.reddit import Reddit
from demandscout.sources.xmd import XMd
from tests.conftest import with_settings


def _item(source, title, full=None):
    return Item(title=title, url=f"https://e.com/{title}", source=source, via="api",
                snippet=title, extra={"full_text": full} if full else {})


@pytest.fixture
def calls(monkeypatch):
    seen = []

    def fake(cls, name):
        async def method(self, *args):
            seen.append((cls.name, args))
            if getattr(self.settings, "region", "") == "fail":
                raise RateLimited("busy")
            return _item(cls.name, "post", "full body"), [_item(cls.name, "c1"), _item(cls.name, "c2")]
        monkeypatch.setattr(cls, name, method)

    fake(XMd, "read")
    fake(Reddit, "thread")
    fake(RedditArchive, "thread")
    fake(HackerNews, "thread")
    return seen


@pytest.mark.parametrize("url,source,args", [
    ("https://x.com/levelsio/status/123", "x_md", ("levelsio", "123", 5)),
    ("twitter.com/a_b/status/9?s=20", "x_md", ("a_b", "9", 5)),
    ("https://mobile.twitter.com/a/statuses/77", "x_md", ("a", "77", 5)),
    ("https://www.reddit.com/r/SaaS/comments/1abcde/some_title/", "reddit_archive", ("1abcde", 5)),
    ("https://old.reddit.com/r/x/comments/zz9/", "reddit_archive", ("zz9", 5)),
    ("https://redd.it/1abcde", "reddit_archive", ("1abcde", 5)),
    ("https://news.ycombinator.com/item?id=42", "hackernews", ("42", 5)),
])
async def test_read_routes_links(ctx, calls, url, source, args):
    r = await tools.read(ctx, url, max_items=5)
    assert calls == [(source, args)]
    assert [i.title for i in r.sections["Post"]] == ["post"]
    assert [i.title for i in r.sections["Replies"]] == ["c1", "c2"]
    assert r.statuses[0].source == source and r.statuses[0].status == "ok"


async def test_read_prefers_official_reddit_when_keyed(ctx, calls):
    c = with_settings(ctx, reddit_client_id="i", reddit_client_secret="s")
    await tools.read(c, "https://www.reddit.com/r/x/comments/abc123/t/")
    assert calls[0][0] == "reddit"


async def test_read_unsupported_link(ctx, calls):
    r = await tools.read(ctx, "https://example.com/post/1")
    assert calls == [] and not r.sections
    assert "X posts, Reddit posts and Hacker News items" in r.notes[0]


async def test_read_failure_is_a_status(ctx, calls):
    r = await tools.read(with_settings(ctx, region="fail"), "https://x.com/a/status/1")
    assert r.statuses[0].status == "rate_limited" and r.statuses[0].message == "busy"
    assert not r.sections.get("Post")


async def test_read_caches(ctx, calls):
    await tools.read(ctx, "https://x.com/a/status/1")
    r = await tools.read(ctx, "https://x.com/a/status/1")
    assert len(calls) == 1 and r.sections["Post"][0].extra["full_text"] == "full body"


async def test_read_rejects_empty(ctx):
    with pytest.raises(ValueError):
        await tools.read(ctx, "  ")
