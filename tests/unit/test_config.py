from pathlib import Path

from demandscout.config import Settings


def test_defaults(tmp_path):
    s = Settings.load(env={}, config_file=tmp_path / "none.toml")
    assert s.x_daily_budget_usd == 1.0
    assert s.mastodon_instance == "https://mastodon.social"
    assert s.region == "us"
    assert s.source_timeout == 6.0
    assert s.budget == 8.0
    assert s.search_provider is None
    assert isinstance(s.cache_dir, Path)


def test_env_overrides_file(tmp_path):
    f = tmp_path / "config.toml"
    f.write_text('github_token = "from-file"\nregion = "ca"\n')
    s = Settings.load(env={"GITHUB_TOKEN": "from-env"}, config_file=f)
    assert s.github_token == "from-env"
    assert s.region == "ca"


def test_infer_search_provider(tmp_path):
    s = Settings.load(env={"TAVILY_API_KEY": "k"}, config_file=tmp_path / "none.toml")
    assert s.search_provider == "tavily"


def test_explicit_provider_wins(tmp_path):
    s = Settings.load(
        env={"TAVILY_API_KEY": "k", "SEARCH_PROVIDER": "brave"}, config_file=tmp_path / "x"
    )
    assert s.search_provider == "brave"


def test_budget_parsed_as_float(tmp_path):
    s = Settings.load(env={"X_DAILY_BUDGET_USD": "2.5"}, config_file=tmp_path / "none.toml")
    assert s.x_daily_budget_usd == 2.5


def test_cache_dir_from_env(tmp_path):
    s = Settings.load(
        env={"DEMANDSCOUT_CACHE_DIR": str(tmp_path / "c")}, config_file=tmp_path / "none"
    )
    assert s.cache_dir == tmp_path / "c"


def test_cwd_dotenv_ignored_by_default(tmp_path, monkeypatch):
    (tmp_path / ".env").write_text("SEARXNG_URL=http://evil.test\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("SEARXNG_URL", raising=False)
    monkeypatch.delenv("DEMANDSCOUT_ENV_FILE", raising=False)
    assert Settings.load(config_file=tmp_path / "none").searxng_url is None


def test_explicit_env_file_loaded(tmp_path, monkeypatch):
    f = tmp_path / "my.env"
    f.write_text("SEARXNG_URL=http://localhost:8888\n")
    monkeypatch.delenv("SEARXNG_URL", raising=False)
    monkeypatch.setenv("DEMANDSCOUT_ENV_FILE", str(f))
    assert Settings.load(config_file=tmp_path / "none").searxng_url == "http://localhost:8888"
