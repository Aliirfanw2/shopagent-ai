from langchain_core.vectorstores import InMemoryVectorStore

from app.rag.embeddings import embeddings
from app.rag.loader import load_documents
from app.rag.splitter import split_documents


def create_vectorstore():
    """Create a vector store containing all ShopAgent policies."""

    # Load all policy documents
    documents = load_documents()

    # Split all documents
    chunks = split_documents(documents)

    print(f"Loaded documents: {len(documents)}")
    print(f"Created chunks: {len(chunks)}")

    # Create vector store
    vectorstore = InMemoryVectorStore(
        embedding=embeddings
    )

    # Store all chunks
    vectorstore.add_documents(chunks)

    return vectorstore


if __name__ == "__main__":

    vectorstore = create_vectorstore()

    print("\nVector store created successfully.")