import json
from pathlib import Path

import respx

from demandscout.sources.remoteok import RemoteOK

FIX = Path(__file__).parent.parent / "fixtures" / "remoteok"
API = "https://remoteok.com/api"


@respx.mock
async def test_remoteok_trending_skips_legal_notice(ctx):
    respx.get(API).respond(json=json.loads((FIX / "api.json").read_text()))
    items = await RemoteOK(ctx).trending(None, "week", 10)
    assert len(items) == 4
    assert all(i.title and i.url.startswith("https://remoteok.com/") for i in items)
    assert all(i.source == "remoteok" for i in items)
    assert items[0].extra["attribution"] == "Remote OK"


@respx.mock
async def test_remoteok_search_uses_tag(ctx):
    route = respx.get(API).respond(json=json.loads((FIX / "api.json").read_text()))
    assert await RemoteOK(ctx).search("Python developer", 5)
    assert route.calls[0].request.url.params["tag"] == "python"


@respx.mock
async def test_remoteok_bad_payload(ctx):
    respx.get(API).respond(json={})
    assert await RemoteOK(ctx).search("x", 3) == []
