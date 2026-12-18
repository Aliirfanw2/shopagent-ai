import hashlib
from pathlib import Path

from langchain_core.documents import Document

DOCUMENT_DIR = Path(__file__).resolve().parent / "documents"

policy = {path.stem: path for path in sorted(DOCUMENT_DIR.glob("*.txt"))}


def load_documents():
    """Load all ShopAgent policy documents."""

    documents = []
    seen = set()
    for policy_name, file_path in policy.items():
        content = file_path.read_text(encoding="utf-8").strip()
        digest = hashlib.sha256(content.encode()).hexdigest()
        if not content or digest in seen:
            continue
        seen.add(digest)
        documents.append(
            Document(
                page_content=content,
                metadata={
                    "source": file_path.name,
                    "policy": policy_name,
                    "revision": digest[:12],
                },
            )
        )
    if not documents:
        raise FileNotFoundError(f"No policy documents found in {DOCUMENT_DIR}")

    return documents


if __name__ == "__main__":
    documents = load_documents()

    print(f"Loaded documents: {len(documents)}")

    for document in documents:
        print("\n--- Document ---")
        print(document.page_content)

        print("\nMetadata:")
        print(document.metadata)
