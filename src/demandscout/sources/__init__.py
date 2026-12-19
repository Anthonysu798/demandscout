"""All sources. Order here is the default display order."""

from __future__ import annotations

from .appstore import AppStore
from .arcticshift import RedditArchive
from .arxiv import Arxiv
from .betalist import BetaList
from .bluesky import Bluesky
from .devto import DevTo
from .echojs import EchoJS
from .github import GitHub
from .hackernews import HackerNews
from .huggingface import HuggingFace
from .juejin import Juejin
from .mastodon import Mastodon
from .medium import Medium
from .npm import Npm
from .producthunt import ProductHunt
from .pypi import PyPI
from .reddit import Reddit
from .remoteok import RemoteOK
from .replicate import Replicate
from .semanticscholar import SemanticScholar
from .stackexchange import StackExchange
from .v2ex import V2EX
from .websearch import ChromeStore, GooglePlay, IndieHackers, RedditWeb, XWeb
from .weworkremotely import WeWorkRemotely
from .wordpress import WordPress
from .x import X
from .xmd import XMd

SOURCE_CLASSES: list = [
    HackerNews, GitHub, ProductHunt, AppStore, HuggingFace, StackExchange, Mastodon, Bluesky,
    Reddit, RedditArchive, X, XMd, IndieHackers, XWeb, RedditWeb, GooglePlay, ChromeStore,
    DevTo, Medium, BetaList, Npm, PyPI, WordPress, Replicate, Arxiv, SemanticScholar,
    EchoJS, RemoteOK, WeWorkRemotely, Juejin, V2EX,
]
