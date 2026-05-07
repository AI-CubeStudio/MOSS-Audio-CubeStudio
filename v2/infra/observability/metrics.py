"""
轻量级内存指标采集器。
"""

from __future__ import annotations

from collections import defaultdict
from threading import Lock


class InMemoryMetrics:
    """线程安全的计数器集合。"""

    def __init__(self):
        self._counters: dict[str, int] = defaultdict(int)
        self._lock = Lock()

    def inc(self, key: str, value: int = 1) -> None:
        """递增计数器。"""
        with self._lock:
            self._counters[key] += value

    def snapshot(self) -> dict[str, int]:
        """返回当前计数器快照。"""
        with self._lock:
            return dict(self._counters)
