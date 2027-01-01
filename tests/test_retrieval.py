from retrieval.hybrid_retrieval import HybridRetriever

if __name__ == "__main__":
    retriever = HybridRetriever()
    query = "How does a Preliminary Design Review (PDR) differ from a Critical Design Review (CDR)?"

    results = retriever.retrieve(query, top_k=3)

    print(f"--- Top 3 Reranked Results for: '{query}' ---")
    for i, doc in enumerate(results, 1):
        print(
            f"\nResult {i} | Score: {doc.metadata['rerank_score']} | "
            f"Section: {doc.metadata.get('h2', 'N/A')} | "
            f"Chunk: {doc.metadata.get('chunk_index')}"
        )
        print(doc.page_content[:350])