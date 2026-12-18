class LocalEmbeddings:
    """Generate embeddings locally using Sentence Transformers."""

    def __init__(self) -> None:
        self._model = None

    def _get_model(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer("all-MiniLM-L6-v2")
        return self._model

    def embed_documents(
        self,
        texts: list[str],
    ) -> list[list[float]]:

        vectors = self._get_model().encode(texts)

        return vectors.tolist()

    def embed_query(
        self,
        text: str,
    ) -> list[float]:

        vector = self._get_model().encode(text)

        return vector.tolist()


embeddings = LocalEmbeddings()
