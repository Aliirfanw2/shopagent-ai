from app.llm import llm
from app.rag.retriever import create_retriever


retriever = create_retriever()


def answer_question(question: str) -> str:
    """Answer a question using only ShopAgent policy documents."""

    documents = retriever.invoke(question)

    if not documents:
        return (
            "I could not find relevant information "
            "in the ShopAgent policies."
        )

    context = "\n\n".join(
        document.page_content
        for document in documents
    )

    prompt = f"""
You are a customer support assistant for ShopAgent.

Answer the customer's question using ONLY the
company policy context provided below.

IMPORTANT RULES:

- Do not use outside knowledge.
- Do not invent information.
- Do not add phone numbers, email addresses,
  refund rules, compensation, response times,
  or procedures that are not present in the context.
- If the context does not contain enough information,
  say that the ShopAgent policies do not provide
  that information.

COMPANY POLICY CONTEXT:

{context}

CUSTOMER QUESTION:

{question}

Answer clearly and briefly.
"""

    response = llm.invoke(prompt)

    return response.content


def main():

    while True:

        question = input("\nCustomer: ")

        if question.lower() in ["exit", "quit"]:
            break

        answer = answer_question(question)

        print("\nAgent:")
        print(answer)


if __name__ == "__main__":
    main()