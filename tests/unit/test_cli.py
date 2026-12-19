import json

import pytest

from demandscout import cli
from demandscout import sources as sources_pkg
from demandscout.models import RunResult
from tests.unit.fakes import FakeDown, FakeForum, FakeKeyed


@pytest.fixture(autouse=True)
def setup(monkeypatch, tmp_path):
    monkeypatch.setattr(sources_pkg, "SOURCE_CLASSES", [FakeForum, FakeDown, FakeKeyed])
    monkeypatch.setenv("DEMANDSCOUT_CACHE_DIR", str(tmp_path))


def test_cli_search_json(capsys):
    assert cli.main(["search", "habit tracker", "--json", "--sources", "fakeforum"]) == 0
    r = RunResult.model_validate_json(capsys.readouterr().out)
    assert len(r.items) == 3


def test_cli_validate_compact(capsys):
    assert cli.main(["validate", "rent receipts", "--audience", "landlords"]) == 0
    out = capsys.readouterr().out
    assert "## Competitors" in out


def test_cli_sources(capsys):
    assert cli.main(["sources"]) == 0
    assert "fakekeyed: needs_setup" in capsys.readouterr().out


def test_cli_doctor_exit_code(capsys):
    assert cli.main(["doctor", "--json"]) == 1  # fakedown errors
    data = json.loads(capsys.readouterr().out)
    assert {s["source"] for s in data["statuses"]} == {"fakeforum", "fakedown", "fakekeyed"}


def test_cli_empty_query_message(capsys):
    assert cli.main(["search", "  "]) == 2
    assert "must not be empty" in capsys.readouterr().err


def test_http_library_logs_quiet():
    import logging

    from demandscout import cli

    logging.getLogger("httpx").setLevel(logging.INFO)
    cli.quiet_libraries()
    assert logging.getLogger("httpx").level == logging.WARNING


def test_cli_trending_region_and_sources_lists_all(capsys, monkeypatch, tmp_path):
    from demandscout import cli, tools

    seen = {}

    async def fake_trending(ctx, sources, topic, window, max_items, region=None):
        seen["region"] = region
        return tools.RunResult()

    monkeypatch.setattr(tools, "trending", fake_trending)
    monkeypatch.setenv("DEMANDSCOUT_CACHE_DIR", str(tmp_path))
    assert cli.main(["trending", "--region", "gb"]) == 0
    assert seen["region"] == "gb"
    args = cli._parser().parse_args(["sources"])
    assert args.max_items == tools.MAX_ITEMS


def test_cli_read_unsupported(capsys):
    assert cli.main(["read", "https://example.com/x"]) == 0
    assert "Hacker News items" in capsys.readouterr().out
