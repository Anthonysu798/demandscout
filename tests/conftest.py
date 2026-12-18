"""Shared pytest fixtures."""

import dataclasses

import pytest

from demandscout.cache import Store
from demandscout.config import Settings
from demandscout.http import Http
from demandscout.registry import Context

UA = "DemandScout/test (+https://github.com/Anthonysu798/demandscout)"


@pytest.fixture
async def ctx(tmp_path):
    settings = Settings(cache_dir=tmp_path, source_timeout=1.0, budget=2.0)
    http = Http(UA, min_interval=0, retry_base=0)
    c = Context(settings=settings, http=http, store=Store(tmp_path / "cache.db"))
    yield c
    await http.aclose()


def with_settings(c: Context, **changes) -> Context:
    return dataclasses.replace(c, settings=dataclasses.replace(c.settings, **changes))
