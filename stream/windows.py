"""One-minute averages by event time. The same function serves the live path and the history path."""
from collections import defaultdict


class Minutes:
    """Collects readings and closes a minute once the watermark has passed it.
    watermark = newest event time seen for that well, minus the allowed delay."""

    def __init__(self, allowed_delay=120):
        self.delay, self.open, self.newest, self.closed = allowed_delay, defaultdict(dict), {}, {}

    def add(self, well: str, second: int, value: float) -> str:
        if second // 60 <= self.closed.get(well, -1):
            return "late"
        minute = self.open[well].setdefault(second // 60, {})
        if second in minute:
            return "duplicate"
        minute[second] = value
        self.newest[well] = max(self.newest.get(well, 0), second)
        return "ok"

    def ready(self, well: str):
        edge = (self.newest.get(well, 0) - self.delay) // 60
        for m in sorted(k for k in self.open[well] if k < edge):
            v = self.open[well].pop(m)
            self.closed[well] = m
            yield m, sum(v[s] for s in sorted(v)) / len(v), len(v)

    def finish(self, well: str):
        self.newest[well] = float("inf") if not self.open[well] else (max(self.open[well]) + 1) * 60 + self.delay + 60
        yield from self.ready(well)
