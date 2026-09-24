from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.rag.loader import load_documents


def split_documents(documents):
    """Split all policy documents into smaller chunks."""

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=100,
    )

    chunks = text_splitter.split_documents(documents)

    return chunks


if __name__ == "__main__":

    documents = load_documents()

    chunks = split_documents(documents)

    print(f"Documents: {len(documents)}")
    print(f"Total chunks: {len(chunks)}")

    for index, chunk in enumerate(chunks, start=1):

        print(f"\n--- Chunk {index} ---")

        print(chunk.page_content)

        print("\nMetadata:")
        print(chunk.metadata)