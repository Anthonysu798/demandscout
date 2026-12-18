import json
from pathlib import Path

import respx

from demandscout.sources.juejin import Juejin

FIX = Path(__file__).parent.parent / "fixtures" / "juejin"
API = "https://api.juejin.cn/recommend_api/v1/article/recommend_all_feed"


@respx.mock
async def test_juejin_trending(ctx):
    route = respx.post(API).respond(json=json.loads((FIX / "feed.json").read_text()))
    items = await Juejin(ctx).trending(None, "week", 3)
    assert json.loads(route.calls[0].request.content)["sort_type"] == 200
    assert items and all(i.title and i.url.startswith("https://juejin.cn/post/") for i in items)
    assert items[0].source == "juejin"
    assert "likes" in items[0].engagement


@respx.mock
async def test_juejin_bad_payload(ctx):
    respx.post(API).respond(json={"err_no": 403, "err_msg": "denied"})
    assert await Juejin(ctx).trending(None, "week", 3) == []
