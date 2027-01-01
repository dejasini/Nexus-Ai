import time
from src.ingestion.extract_pdf import extract_pdf
if __name__ == "__main__":
    test_file = "data/raw/nasa_systems_engineering_handbook_0.pdf"
    
    start_time = time.perf_counter()
    docs = extract_pdf(test_file)
    elapsed = time.perf_counter() - start_time

    print(f"Extracted {docs[0].metadata['total_pages']} pages in {elapsed:.2f}s")
    print("Metadata:", docs[0].metadata)
    print("Content preview:\n", docs[0].page_content[:500])