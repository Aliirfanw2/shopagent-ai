from langchain_core.vectorstores import InMemoryVectorStore

from app.rag.embeddings import embeddings
from app.rag.loader import load_documents
from app.rag.splitter import split_documents


class PolicyVectorStore(InMemoryVectorStore):
    """InMemoryVectorStore returns cosine similarities, not distance values."""

    def _select_relevance_score_fn(self):
        return lambda score: max(0.0, min(1.0, float(score)))


def create_vectorstore():
    """Create a vector store containing all ShopAgent policies."""

    # Load all policy documents
    documents = load_documents()

    # Split all documents
    chunks = split_documents(documents)

    if not chunks:
        raise ValueError("Policy documents did not produce any searchable chunks")

    # Create vector store
    vectorstore = PolicyVectorStore(embedding=embeddings)

    # Store all chunks
    vectorstore.add_documents(chunks)

    return vectorstore


if __name__ == "__main__":
    vectorstore = create_vectorstore()

    print("\nVector store created successfully.")
