"""Opt-in embedding integration; requires provisioned all-MiniLM-L6-v2 cache."""

import os

import pytest

from app.rag.retriever import create_retriever


@pytest.mark.skipif(os.getenv("SHOPAGENT_REAL_RAG_TEST") != "1", reason="Real embedding smoke test is opt-in")
def test_real_embedding_relevance():
    retrieval = create_retriever()
    documents = retrieval.invoke("What is the shipping policy?")
    assert any(document.metadata["policy"] == "shipping_policy" for document in documents)
    assert not retrieval.invoke("How do I tune a quantum chromodynamics particle accelerator?")
    for question in (
        "Does ShopAgent offer telephone support in Spanish?",
        "Is there a special exemption for holiday refunds?",
    ):
        assert not retrieval.invoke(question)
    assert any(
        doc.metadata["policy"] == "shipping_policy"
        for doc in retrieval.invoke("How do carrier conditions affect delivery times?")
    )
