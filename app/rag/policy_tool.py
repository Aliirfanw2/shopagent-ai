from threading import BoundedSemaphore
from time import monotonic

from langchain_core.tools import tool

from app.rag.retriever import create_retriever
from app.telemetry import count, elapsed

_slots = BoundedSemaphore(1)


@tool
def search_policy(question: str) -> str:
    """
    Search ShopAgent company policies for information
    about refunds, returns, shipping, delivery,
    orders, and other company rules.
    """

    if not question or not question.strip():
        return "Please provide a policy question."

    if not _slots.acquire(blocking=False):
        count("rag_busy")
        return "Policy search is busy. Please try again shortly."
    started = monotonic()
    try:
        documents = create_retriever().invoke(question.strip())
    except Exception:
        count("rag_error")
        return "POLICY_SEARCH_UNAVAILABLE: I could not verify the policy information right now. Please contact support."

    finally:
        elapsed("rag", started)
        _slots.release()

    if not documents:
        count("rag_no_evidence")
        return "I could not find relevant policy information. Please contact support."

    count("rag_evidence")
    results = []

    for document in documents:
        policy_name = document.metadata.get(
            "policy",
            "unknown",
        )

        source = policy_name + ".txt"
        revision = document.metadata.get("revision")
        citation = f"{source} (revision {revision})" if revision else source

        results.append(
            f"""
POLICY: {policy_name}

SOURCE: {citation}

POLICY CONTENT:
{document.page_content[:2000]}
"""
        )

    return (
        "Related policy excerpts follow. If they do not address your specific question, contact ShopAgent support.\n"
        + "\n\n".join(results)
    )
