"""Settings: environment variables > ~/.config/demandscout/config.toml > defaults."""

from __future__ import annotations

import os
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, fields
from pathlib import Path

import platformdirs

CONFIG_FILE = Path.home() / ".config" / "demandscout" / "config.toml"

# field name -> environment variable
ENV_NAMES = {
    "github_token": "GITHUB_TOKEN",
    "x_bearer_token": "X_BEARER_TOKEN",
    "x_daily_budget_usd": "X_DAILY_BUDGET_USD",
    "reddit_client_id": "REDDIT_CLIENT_ID",
    "reddit_client_secret": "REDDIT_CLIENT_SECRET",
    "bluesky_handle": "BLUESKY_HANDLE",
    "bluesky_app_password": "BLUESKY_APP_PASSWORD",
    "mastodon_instance": "MASTODON_INSTANCE",
    "search_provider": "SEARCH_PROVIDER",
    "brave_api_key": "BRAVE_API_KEY",
    "tavily_api_key": "TAVILY_API_KEY",
    "exa_api_key": "EXA_API_KEY",
    "searxng_url": "SEARXNG_URL",
    "semantic_scholar_api_key": "SEMANTIC_SCHOLAR_API_KEY",
    "stackexchange_key": "STACKEXCHANGE_KEY",
    "x_md_url": "X_MD_URL",
    "x_md_api_key": "X_MD_API_KEY",
    "http_token": "DEMANDSCOUT_HTTP_TOKEN",
    "cache_dir": "DEMANDSCOUT_CACHE_DIR",
    "region": "DEMANDSCOUT_REGION",
    "source_timeout": "DEMANDSCOUT_SOURCE_TIMEOUT",
    "budget": "DEMANDSCOUT_BUDGET",
}

# first configured key decides the provider when SEARCH_PROVIDER is unset
_PROVIDER_KEYS = [
    ("searxng", "searxng_url"),
    ("brave", "brave_api_key"),
    ("tavily", "tavily_api_key"),
    ("exa", "exa_api_key"),
]


@dataclass(frozen=True)
class Settings:
    github_token: str | None = None
    x_bearer_token: str | None = None
    x_daily_budget_usd: float = 1.0
    reddit_client_id: str | None = None
    reddit_client_secret: str | None = None
    bluesky_handle: str | None = None
    bluesky_app_password: str | None = None
    mastodon_instance: str = "https://mastodon.social"
    search_provider: str | None = None
    brave_api_key: str | None = None
    tavily_api_key: str | None = None
    exa_api_key: str | None = None
    searxng_url: str | None = None
    semantic_scholar_api_key: str | None = None
    stackexchange_key: str | None = None
    x_md_url: str = "https://mdfromx.com"
    x_md_api_key: str | None = None
    http_token: str | None = None
    cache_dir: Path = Path(platformdirs.user_cache_path("demandscout"))
    region: str = "us"
    source_timeout: float = 6.0
    budget: float = 8.0

    @classmethod
    def load(
        cls, env: Mapping[str, str] | None = None, config_file: Path | None = None
    ) -> Settings:
        if env is None:
            # A .env file is read only when named explicitly, never implicitly from the
            # current directory (a cloned repo could otherwise redirect our settings).
            env_file = os.environ.get("DEMANDSCOUT_ENV_FILE")
            dotenv = _read_dotenv(Path(env_file).expanduser()) if env_file else {}
            env = {**dotenv, **os.environ}
        path = config_file or CONFIG_FILE
        file_values: dict = {}
        if path.is_file():
            with path.open("rb") as fh:
                file_values = tomllib.load(fh)

        values: dict = {}
        for f in fields(cls):
            raw = env.get(ENV_NAMES[f.name])
            if raw in (None, ""):
                raw = file_values.get(f.name)
            if raw in (None, ""):
                continue
            if f.name in ("x_daily_budget_usd", "source_timeout", "budget"):
                raw = float(raw)
            elif f.name == "cache_dir":
                raw = Path(str(raw)).expanduser()
            else:
                raw = str(raw)
            values[f.name] = raw

        if "search_provider" not in values:
            for provider, key in _PROVIDER_KEYS:
                if values.get(key):
                    values["search_provider"] = provider
                    break
        return cls(**values)


def _read_dotenv(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.is_file():
        return out
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        out[key.strip()] = value.strip().strip('"').strip("'")
    return out
