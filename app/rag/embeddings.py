from sentence_transformers import SentenceTransformer


model = SentenceTransformer(
    "all-MiniLM-L6-v2"
)


class LocalEmbeddings:
    """Generate embeddings locally using Sentence Transformers."""

    def embed_documents(
        self,
        texts: list[str],
    ) -> list[list[float]]:

        vectors = model.encode(texts)

        return vectors.tolist()

    def embed_query(
        self,
        text: str,
    ) -> list[float]:

        vector = model.encode(text)

        return vector.tolist()


embeddings = LocalEmbeddings()