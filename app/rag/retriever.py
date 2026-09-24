from app.rag.vectorstore import create_vectorstore


def create_retriever():
    """Create a retriever for all ShopAgent policy documents."""

    vectorstore = create_vectorstore()

    retriever = vectorstore.as_retriever(
        search_kwargs={
            "k": 3
        }
    )

    return retriever


if __name__ == "__main__":

    retriever = create_retriever()

    question = input("\nQuestion: ")

    documents = retriever.invoke(question)

    print("\nRetrieved documents:")

    for index, document in enumerate(
        documents,
        start=1,
    ):

        print(f"\n--- Result {index} ---")

        print(document.page_content)

        print("\nMetadata:")
        print(document.metadata)