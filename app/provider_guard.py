"""Fail fast on saturation and repeated provider outages."""

from threading import BoundedSemaphore, Lock
from time import monotonic

from fastapi import HTTPException

from app.telemetry import count, elapsed


class ProviderGuard:
    def __init__(self, concurrency: int = 4, threshold: int = 3, cooldown: float = 30):
        self.slots = BoundedSemaphore(concurrency)
        self.lock = Lock()
        self.threshold = threshold
        self.cooldown = cooldown
        self.failures = 0
        self.reopen_at = 0.0
        self.probe = False
        self.generation = 0

    def call(self, invoke):
        if not self.slots.acquire(blocking=False):
            count("model_busy")
            raise HTTPException(
                503, "Model is busy. Try /status ORDER_ID or try again shortly.", headers={"Retry-After": "2"}
            )
        try:
            with self.lock:
                now = monotonic()
                if self.reopen_at > now or self.probe:
                    count("model_circuit_open")
                    raise HTTPException(
                        503, "Model temporarily unavailable. Try /status ORDER_ID.", headers={"Retry-After": "30"}
                    )
                testing = bool(self.reopen_at)
                self.probe = testing
                generation = self.generation
            started = monotonic()
            try:
                response = invoke()
            except Exception:
                count("model_provider_failure")
                with self.lock:
                    if generation == self.generation:
                        self.failures += 1
                        if testing or self.failures >= self.threshold:
                            self.reopen_at = monotonic() + self.cooldown
                            self.generation += 1
                            self.probe = False
                raise
            else:
                with self.lock:
                    if generation == self.generation:
                        self.failures = 0
                        self.reopen_at = 0.0
                        self.probe = False
                return response
            finally:
                elapsed("model", started)
        finally:
            self.slots.release()


model_guard = ProviderGuard()
