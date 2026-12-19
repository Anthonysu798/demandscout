"""Live smoke test: every source either answers or says what setup it needs."""

import httpx
import pytest

from demandscout.http import RateLimited
from demandscout.registry import NeedsSetup, make_context
from demandscout.sources import SOURCE_CLASSES


@pytest.mark.live
@pytest.mark.parametrize("cls", SOURCE_CLASSES, ids=[c.name for c in SOURCE_CLASSES])
async def test_source_live(cls, tmp_path, monkeypatch):
    monkeypatch.setenv("DEMANDSCOUT_CACHE_DIR", str(tmp_path))
    ctx = make_context()
    src = cls(ctx)
    try:
        if not src.configured():
            pytest.skip(f"needs setup: {src.setup_hint}")
        try:
            n = await src.health()
        except NeedsSetup as exc:
            pytest.skip(f"needs setup: {exc}")
        except RateLimited as exc:
            pytest.skip(f"rate limited right now: {exc}")
        except httpx.TimeoutException as exc:
            # The tools report this as a `timeout` status; an upstream outage isn't our bug.
            pytest.skip(f"{src.name} didn't answer in time (upstream outage?): {exc!r}")
        assert n >= 1
    finally:
        await ctx.http.aclose()
