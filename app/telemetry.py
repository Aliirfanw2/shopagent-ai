"""Bounded, worker-local telemetry. Metric names and labels are selected by callers."""

import json
import logging
from collections import defaultdict
from contextvars import ContextVar
from threading import Lock
from time import monotonic

request_id: ContextVar[str | None] = ContextVar("request_id", default=None)
logger = logging.getLogger("shopagent")
_lock = Lock()
_counts: dict[str, int] = defaultdict(int)
_timings: dict[str, list[float]] = {}
BUCKETS = (5, 25, 100, 250, 1000, 5000, 30000)


def count(name: str, amount: int = 1) -> None:
    with _lock:
        _counts[name] += amount


def elapsed(name: str, started: float) -> None:
    ms = (monotonic() - started) * 1000
    with _lock:
        entry = _timings.setdefault(name, [0.0] * (3 + len(BUCKETS)))
        entry[0] += 1
        entry[1] += ms
        entry[2] = max(entry[2], ms)
        for index, bound in enumerate(BUCKETS, 3):
            if ms <= bound:
                entry[index] += 1


def snapshot() -> dict:
    with _lock:
        return {
            "scope": "worker",
            "counters": dict(_counts),
            "latency_ms": {
                name: {
                    "count": values[0],
                    "sum": round(values[1], 3),
                    "max": round(values[2], 3),
                    "le": dict(zip(BUCKETS, values[3:], strict=True)),
                }
                for name, values in _timings.items()
            },
        }


def workflow_event(workflow_id: str, operation: str, outcome: str) -> None:
    logger.info(
        json.dumps(
            {
                "event": "workflow",
                "request_id": request_id.get(),
                "workflow_id": workflow_id,
                "operation": operation,
                "outcome": outcome,
            }
        )
    )
