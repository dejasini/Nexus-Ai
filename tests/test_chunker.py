from src.ingestion.extract_pdf import extract_pdf
from ingestion.chunker import chunk_documents

if __name__ == "__main__":
    test_file = "data/raw/nasa_systems_engineering_handbook_0.pdf"

    docs = extract_pdf(test_file)
    chunks = chunk_documents(docs)

    print(f"Total chunks created: {len(chunks)}")
    print("\n--- Sample Chunk Metadata ---")
    print(chunks[150].metadata)
    print("\n--- Sample Chunk Content ---")
    print(chunks[150].page_content[:500])