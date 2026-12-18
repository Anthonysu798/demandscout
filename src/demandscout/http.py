"""One polite HTTP client: honest User-Agent, robots.txt, per-host pacing, bounded retries."""

from __future__ import annotations

import asyncio
import time
import urllib.robotparser
from typing import Any
from urllib.parse import urlsplit

import httpx

RETRY_STATUSES = {429, 502, 503, 504}
MAX_RETRIES = 2
MAX_RETRY_AFTER = 5.0
ROBOTS_TOKEN = "DemandScout"
ROBOTS_RETRY = 600.0  # seconds before re-reading a robots.txt that could not be read


class Blocked(Exception):
    """robots.txt does not allow this URL for our user agent."""


class RateLimited(Exception):
    """The host keeps answering 429, or asks us to wait longer than we can."""


class Http:
    def __init__(self, user_agent: str, min_interval: float = 0.5, retry_base: float = 1.0):
        self.user_agent = user_agent
        self.min_interval = min_interval
        self.retry_base = retry_base
        self._client = httpx.AsyncClient(
            http2=True,
            follow_redirects=True,
            headers={"User-Agent": user_agent},
            timeout=httpx.Timeout(10.0),
        )
        self._last_start: dict[str, float] = {}
        self._host_locks: dict[str, asyncio.Lock] = {}
        self._robots: dict[str, tuple[str, Any]] = {}

    async def aclose(self) -> None:
        await self._client.aclose()

    async def _pace(self, host: str) -> None:
        if self.min_interval <= 0 or _is_local(host):
            return
        lock = self._host_locks.setdefault(host, asyncio.Lock())
        async with lock:
            wait = self._last_start.get(host, 0) + self.min_interval - time.monotonic()
            if wait > 0:
                await asyncio.sleep(wait)
            self._last_start[host] = time.monotonic()

    async def _allowed(self, url: str) -> bool:
        """robots.txt per RFC 9309: 4xx means no rules; 5xx or unreachable means disallow all,
        retried after ROBOTS_RETRY seconds."""
        parts = urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        cached = self._robots.get(origin)
        if cached is None or (cached[0] == "unreachable" and time.monotonic() >= cached[1]):
            try:
                r = await self._client.get(f"{origin}/robots.txt", timeout=5.0)
                if r.status_code >= 500:
                    cached = ("unreachable", time.monotonic() + ROBOTS_RETRY)
                elif r.status_code == 200:
                    parser = urllib.robotparser.RobotFileParser()
                    parser.parse(r.text.splitlines())
                    cached = ("rules", parser)
                else:
                    cached = ("none", None)
            except httpx.HTTPError:
                cached = ("unreachable", time.monotonic() + ROBOTS_RETRY)
            self._robots[origin] = cached
        kind, value = cached
        if kind == "unreachable":
            raise Blocked(f"could not read {origin}/robots.txt; not fetching until it answers")
        return True if kind == "none" else value.can_fetch(ROBOTS_TOKEN, url)

    async def request(
        self, method: str, url: str, *, check_robots: bool = False, timeout: float = 6.0, **kw: Any
    ) -> httpx.Response:
        if check_robots and not await self._allowed(url):
            raise Blocked(f"robots.txt disallows {url}")
        host = urlsplit(url).netloc
        for attempt in range(MAX_RETRIES + 1):
            await self._pace(host)
            response = await self._client.request(method, url, timeout=timeout, **kw)
            if response.status_code == 403 and response.headers.get("x-ratelimit-remaining") == "0":
                raise RateLimited(f"{host} rate limit reached")
            if response.status_code not in RETRY_STATUSES:
                response.raise_for_status()
                return response
            delay = _retry_after(response)
            if delay is not None and delay > MAX_RETRY_AFTER:
                raise RateLimited(f"{host} asked us to wait {delay:.0f}s")
            if attempt == MAX_RETRIES:
                break
            await asyncio.sleep(delay if delay is not None else self.retry_base * (attempt + 1))
        if response.status_code == 429:
            raise RateLimited(f"{host} kept answering 429")
        response.raise_for_status()
        return response

    async def get(self, url: str, *, params: Any = None, headers: Any = None, **kw: Any):
        return await self.request("GET", url, params=params, headers=headers, **kw)

    async def post(self, url: str, *, json: Any = None, data: Any = None, headers: Any = None,
                   auth: Any = None, **kw: Any):
        return await self.request(
            "POST", url, json=json, data=data, headers=headers, auth=auth, **kw
        )


def _is_local(netloc: str) -> bool:
    host = netloc.rsplit("@", 1)[-1]
    host = host[1:].split("]", 1)[0] if host.startswith("[") else host.split(":", 1)[0]
    return host in ("localhost", "127.0.0.1", "::1") or host.endswith(".localhost")


def _retry_after(response: httpx.Response) -> float | None:
    value = response.headers.get("Retry-After")
    if value is None:
        return None
    try:
        return max(0.0, float(value))
    except ValueError:
        return MAX_RETRY_AFTER + 1  # an HTTP date: treat as "too long"
