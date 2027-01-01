from langchain_core.documents import Document
from rank_bm25 import BM25Okapi
from sentence_transformers import CrossEncoder

from ingestion.vector_store import load_vector_store


class HybridRetriever:
    def __init__(self, reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
        self.vector_store = load_vector_store()
        self.reranker = CrossEncoder(reranker_model)

        # Load stored documents from Chroma to build the BM25 keyword index
        stored = self.vector_store.get(include=["documents", "metadatas"])
        self.documents = [
            Document(page_content=text, metadata=meta)
            for text, meta in zip(stored["documents"], stored["metadatas"])
        ]
        tokenized_corpus = [doc.page_content.lower().split() for doc in self.documents]
        self.bm25 = BM25Okapi(tokenized_corpus)

    def _bm25_search(self, query: str, k: int = 10) -> list[Document]:
        scores = self.bm25.get_scores(query.lower().split())
        top_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:k]
        return [self.documents[i] for i in top_indices]

    def _reciprocal_rank_fusion(
        self,
        vector_docs: list[Document],
        bm25_docs: list[Document],
        k: int = 60,
    ) -> list[Document]:
        """Merges and deduplicates results from both retrievers."""
        scores: dict[str, float] = {}
        doc_map: dict[str, Document] = {}

        for doc_list in (vector_docs, bm25_docs):
            for rank, doc in enumerate(doc_list):
                key = f"{doc.metadata.get('file_name')}_{doc.metadata.get('chunk_index')}"
                doc_map[key] = doc
                scores[key] = scores.get(key, 0.0) + 1.0 / (k + rank + 1)

        ranked_keys = sorted(scores, key=lambda key: scores[key], reverse=True)
        return [doc_map[key] for key in ranked_keys]

    def retrieve(self, query: str, top_k: int = 5, fetch_k: int = 15) -> list[Document]:
        """Runs hybrid search (vector + BM25) and reranks the top candidates."""
        vector_docs = self.vector_store.similarity_search(query, k=fetch_k)
        bm25_docs = self._bm25_search(query, k=fetch_k)

        fused_docs = self._reciprocal_rank_fusion(vector_docs, bm25_docs)[:fetch_k]

        # Rerank fused candidates with the Cross-Encoder
        pairs = [(query, doc.page_content) for doc in fused_docs]
        rerank_scores = self.reranker.predict(pairs)

        scored_docs = sorted(
            zip(fused_docs, rerank_scores),
            key=lambda item: item[1],
            reverse=True,
        )

        top_docs: list[Document] = []
        for doc, score in scored_docs[:top_k]:
            doc.metadata["rerank_score"] = round(float(score), 4)
            top_docs.append(doc)

        return top_docs