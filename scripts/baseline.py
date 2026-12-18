"""Synthetic in-process API baseline. No network calls or live customer data."""

import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter
from uuid import uuid4

from fastapi.testclient import TestClient


def main():
    with TemporaryDirectory() as folder:
        os.environ["DATABASE_URL"] = "sqlite:///" + (Path(folder) / "baseline.db").as_posix()
        from app.auth import Principal, customer
        from app.database.connection import SessionLocal, init_db
        from app.main import app
        from app.models.order import Order

        init_db()
        with SessionLocal.begin() as db:
            db.add(Order(order_id="BASELINE", customer_id="synthetic", status="Shipped"))
        app.dependency_overrides[customer] = lambda: Principal("synthetic", frozenset({"customer"}))
        os.environ["RATE_LIMIT_PER_MINUTE"] = "1000"
        with TestClient(app) as client, ThreadPoolExecutor(8) as pool:

            def request(_):
                started = perf_counter()
                response = client.post(
                    "/api/chat",
                    json={
                        "message": "/status BASELINE",
                        "thread_id": "synthetic",
                        "request_id": str(uuid4()),
                    },
                )
                return response.status_code, (perf_counter() - started) * 1000

            started = perf_counter()
            results = list(pool.map(request, range(120)))
            duration = perf_counter() - started
        statuses = [code for code, _ in results]
        latency = sorted(ms for _, ms in results)
        print(
            json.dumps(
                {
                    "requests": len(results),
                    "concurrency": 8,
                    "successful": statuses.count(200),
                    "status_counts": {status: statuses.count(status) for status in set(statuses)},
                    "requests_per_second": round(len(results) / duration, 2),
                    "p50_ms": round(median(latency), 2),
                    "p95_ms": round(latency[113], 2),
                }
            )
        )
        if any(code != 200 for code in statuses):
            raise SystemExit(1)


if __name__ == "__main__":
    main()
