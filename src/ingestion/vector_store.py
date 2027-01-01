from pathlib import Path
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

PERSIST_DIR = Path("data/chroma_db")
COLLECTION_NAME = "nexus_ai_docs"


def get_embedding_model():
    """Returns the embedding model used for both indexing and querying."""
    return HuggingFaceEmbeddings(
        model_name="BAAI/bge-small-en-v1.5",
        encode_kwargs={"normalize_embeddings": True},
    )


def create_vector_store(chunks: list[Document]) -> Chroma:
    """Embeds chunks and persists them to a local Chroma vector store."""
    embeddings = get_embedding_model()

    vector_store = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name=COLLECTION_NAME,
        persist_directory=str(PERSIST_DIR),
    )
    return vector_store


def load_vector_store() -> Chroma:
    """Loads an existing Chroma vector store from disk."""
    if not PERSIST_DIR.exists():
        raise FileNotFoundError(
            f"Vector store not found at {PERSIST_DIR}. Run ingestion first."
        )

    embeddings = get_embedding_model()
    return Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=str(PERSIST_DIR),
    )