"""SQLite store: response cache (with stale fallback), API spend, source health."""

from __future__ import annotations

import json
import sqlite3
import threading
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .models import SourceStatus

STALE_KEEP_SECONDS = 7 * 24 * 3600


def _today() -> str:
    return datetime.now(UTC).date().isoformat()


class Store:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.executescript(
            """
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, value TEXT, expires REAL);
            CREATE TABLE IF NOT EXISTS spend (service TEXT, day TEXT, usd REAL,
                PRIMARY KEY (service, day));
            CREATE TABLE IF NOT EXISTS health (source TEXT PRIMARY KEY, status TEXT);
            """
        )

    def get(self, key: str) -> tuple[Any, bool] | None:
        with self._lock:
            row = self._db.execute(
                "SELECT value, expires FROM cache WHERE key = ?", (key,)
            ).fetchone()
        if row is None:
            return None
        value, expires = row
        now = time.time()
        if now > expires + STALE_KEEP_SECONDS:
            return None
        return json.loads(value), now < expires

    def set(self, key: str, value: Any, ttl: int) -> None:
        with self._lock, self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO cache VALUES (?, ?, ?)",
                (key, json.dumps(value, default=str), time.time() + ttl),
            )
            self._db.execute(
                "DELETE FROM cache WHERE expires < ?", (time.time() - STALE_KEEP_SECONDS,)
            )

    def add_spend(self, service: str, usd: float) -> None:
        with self._lock, self._db:
            self._db.execute(
                "INSERT INTO spend VALUES (?, ?, ?) ON CONFLICT(service, day) "
                "DO UPDATE SET usd = usd + excluded.usd",
                (service, _today(), usd),
            )

    def spent_today(self, service: str) -> float:
        with self._lock:
            row = self._db.execute(
                "SELECT usd FROM spend WHERE service = ? AND day = ?", (service, _today())
            ).fetchone()
        return round(row[0], 6) if row else 0.0

    def record_health(self, statuses: list[SourceStatus]) -> None:
        with self._lock, self._db:
            self._db.executemany(
                "INSERT OR REPLACE INTO health VALUES (?, ?)",
                [(s.source, s.model_dump_json()) for s in statuses],
            )

    def last_health(self) -> dict[str, SourceStatus]:
        with self._lock:
            rows = self._db.execute("SELECT source, status FROM health").fetchall()
        return {src: SourceStatus.model_validate_json(js) for src, js in rows}
