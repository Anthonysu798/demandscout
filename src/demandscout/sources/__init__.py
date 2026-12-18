"""All sources. Order here is the default display order."""

from __future__ import annotations

from .appstore import AppStore
from .bluesky import Bluesky
from .github import GitHub
from .hackernews import HackerNews
from .huggingface import HuggingFace
from .mastodon import Mastodon
from .producthunt import ProductHunt
from .reddit import Reddit
from .stackexchange import StackExchange
from .websearch import ChromeStore, GooglePlay, IndieHackers, RedditWeb, XWeb
from .x import X

SOURCE_CLASSES: list = [
    HackerNews, GitHub, ProductHunt, AppStore, HuggingFace, StackExchange, Mastodon, Bluesky,
    Reddit, X, IndieHackers, XWeb, RedditWeb, GooglePlay, ChromeStore,
]
