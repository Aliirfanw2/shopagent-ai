from langchain.tools import tool

from app.rag.retriever import create_retriever


retriever = create_retriever()


@tool
def search_policy(question: str) -> str:
    """
    Search ShopAgent company policies for information
    about refunds, returns, shipping, delivery,
    orders, and other company rules.
    """

    documents = retriever.invoke(question)

    if not documents:
        return "NO_POLICY_INFORMATION_FOUND"

    results = []

    for document in documents:

        policy_name = document.metadata.get(
            "policy",
            "unknown",
        )

        source = document.metadata.get(
            "source",
            "unknown",
        )

        results.append(
            f"""
POLICY: {policy_name}

SOURCE: {source}

POLICY CONTENT:
{document.page_content}
"""
        )

    return "\n\n".join(results)