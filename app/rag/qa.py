"""Return retrieved evidence verbatim instead of unsupported generated policy claims."""


def answer_question(question: str) -> str:
    from app.rag.policy_tool import search_policy

    return search_policy.invoke({"question": question})
