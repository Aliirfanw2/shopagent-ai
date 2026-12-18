"""Evaluate the bundled benchmark against the real index and embedding model."""

import json
from pathlib import Path
from statistics import mean
from time import perf_counter

from app.rag.retriever import create_retriever


def main():
    cases = json.loads((Path(__file__).resolve().parents[1] / "docs/rag-evaluation.json").read_text())
    started = perf_counter()
    retriever = create_retriever()
    cold_ms = (perf_counter() - started) * 1000
    recalls, reciprocal_ranks, abstentions, latencies = [], [], [], []
    for case in cases:
        start = perf_counter()
        docs = retriever.invoke(case["query"])
        latencies.append((perf_counter() - start) * 1000)
        actual = list(dict.fromkeys(doc.metadata["policy"] for doc in docs))
        expected = set(case["expected_sources"])
        if expected:
            recalls.append(len(expected.intersection(actual)) / len(expected))
            reciprocal_ranks.append(next((1 / rank for rank, source in enumerate(actual, 1) if source in expected), 0))
        else:
            abstentions.append(not actual)
        print(json.dumps({"query": case["query"], "expected": sorted(expected), "retrieved": actual}))
    print(
        json.dumps(
            {
                "cases": len(cases),
                "k": 3,
                "recall_at_k": mean(recalls),
                "mrr_at_k": mean(reciprocal_ranks),
                "unanswerable_abstention": mean(abstentions),
                "cold_index_ms": round(cold_ms, 2),
                "mean_query_ms": round(mean(latencies), 2),
            }
        )
    )


if __name__ == "__main__":
    main()
