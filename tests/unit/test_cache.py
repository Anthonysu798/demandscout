from datetime import UTC, datetime

from demandscout import cache as cache_mod
from demandscout.cache import Store
from demandscout.models import SourceStatus


def test_get_missing(tmp_path):
    assert Store(tmp_path / "c.db").get("nope") is None


def test_fresh_then_stale(tmp_path):
    s = Store(tmp_path / "c.db")
    s.set("k", {"a": 1}, ttl=60)
    assert s.get("k") == ({"a": 1}, True)
    s.set("k", {"a": 2}, ttl=0)
    assert s.get("k") == ({"a": 2}, False)


def test_survives_reopen(tmp_path):
    Store(tmp_path / "c.db").set("k", [1, 2], ttl=60)
    assert Store(tmp_path / "c.db").get("k") == ([1, 2], True)


def test_spend_by_day(tmp_path, monkeypatch):
    s = Store(tmp_path / "c.db")
    monkeypatch.setattr(cache_mod, "_today", lambda: "2026-12-17")
    s.add_spend("x", 0.25)
    s.add_spend("x", 0.25)
    assert s.spent_today("x") == 0.5
    monkeypatch.setattr(cache_mod, "_today", lambda: "2026-12-18")
    assert s.spent_today("x") == 0.0


def test_health_roundtrip(tmp_path):
    s = Store(tmp_path / "c.db")
    s.record_health([SourceStatus(source="hn", status="ok", count=3)])
    s.record_health([SourceStatus(source="x", status="needs_setup", message="m")])
    h = s.last_health()
    assert h["hn"].count == 3
    assert h["x"].status == "needs_setup"


def test_today_is_utc_date():
    assert cache_mod._today() == datetime.now(UTC).date().isoformat()
