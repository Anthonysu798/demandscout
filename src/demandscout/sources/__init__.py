"""All sources. Order here is the default display order."""

from __future__ import annotations

from .appstore import AppStore
from .bluesky import Bluesky
from .github import GitHub
from .hackernews import HackerNews
from .huggingface import HuggingFace
from .mastodon import Mastodon
from .producthunt import ProductHunt
from .stackexchange import StackExchange

SOURCE_CLASSES: list = [
    HackerNews, GitHub, ProductHunt, AppStore, HuggingFace, StackExchange, Mastodon, Bluesky,
]
