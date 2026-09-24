from langchain_community.document_loaders import TextLoader


policy = {
    "refund_policy": "app/rag/documents/refund_policy.txt",
    "faq": "app/rag/documents/faq.txt",
    "return_policy": "app/rag/documents/return_policy.txt",
    "shipping_policy": "app/rag/documents/shipping_policy.txt",
}


def load_documents():
    """Load all ShopAgent policy documents."""

    documents = []

    for policy_name, file_path in policy.items():

        loader = TextLoader(
            file_path,
            encoding="utf-8",
        )

        loaded_documents = loader.load()

        for document in loaded_documents:
            document.metadata["policy"] = policy_name

        documents.extend(loaded_documents)

    return documents


if __name__ == "__main__":

    documents = load_documents()

    print(f"Loaded documents: {len(documents)}")

    for document in documents:

        print("\n--- Document ---")
        print(document.page_content)

        print("\nMetadata:")
        print(document.metadata)