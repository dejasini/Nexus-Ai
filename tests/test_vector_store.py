from src.ingestion.extract_pdf import extract_pdf
from ingestion.chunker import chunk_documents
from ingestion.vector_store import create_vector_store, load_vector_store

if __name__ == "__main__":
    test_file = "data/raw/nasa_systems_engineering_handbook_0.pdf"

    # 1. Extract and chunk
    print("Extracting and chunking PDF...")
    docs = extract_pdf(test_file)
    chunks = chunk_documents(docs)

    # 2. Index into ChromaDB
    print(f"Embedding and storing {len(chunks)} chunks...")
    create_vector_store(chunks)
    print("Vector store saved successfully.")

    # 3. Verify retrieval by loading from disk and querying
    db = load_vector_store()
    query = "What are the key competencies for systems engineers?"
    results = db.similarity_search(query, k=3)

    print(f"\n--- Top 3 Results for: '{query}' ---")
    for i, doc in enumerate(results, 1):
        print(f"\nResult {i} | Section: {doc.metadata.get('h2', 'N/A')}")
        print(doc.page_content[:300])