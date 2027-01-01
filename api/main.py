import shutil
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import agents.graph_rag as rag_graph
from ingestion.chunker import chunk_documents
from ingestion.extract_pdf import extract_pdf
from ingestion.vector_store import create_vector_store
from retrieval.hybrid_retrieval import HybridRetriever


# 1. Startup/Shutdown Lifecycle (replaces @st.cache_resource)
@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.rag_app = rag_graph.build_rag_graph()
    yield


app = FastAPI(title="Nexus AI API", lifespan=lifespan)

# 2. CORS (lets localhost:5173 call localhost:8000 in the browser)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


# 3. Pydantic Contracts (validates incoming & outgoing JSON)
class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1)
    thread_id: str = Field(default="default-session", min_length=1, max_length=255)


class SourceItem(BaseModel):
    file: str
    section: str
    chunk: str | int
    score: str | float
    preview: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceItem]


class UploadResponse(BaseModel):
    filename: str
    chunks_indexed: int


# 4. Endpoints
@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/upload", response_model=UploadResponse)
def upload_pdf(file: UploadFile):
    if not file.filename or Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    # Strip any directory path sent by the browser for safety
    safe_name = Path(file.filename).name
    save_dir = Path("data/raw")
    save_dir.mkdir(parents=True, exist_ok=True)
    file_path = save_dir / safe_name

    try:
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        docs = extract_pdf(file_path)
        chunks = chunk_documents(docs)
        create_vector_store(chunks)

        # Refresh the module-level retriever so BM25 + Chroma see the new chunks
        rag_graph.retriever = HybridRetriever()
        return UploadResponse(filename=safe_name, chunks_indexed=len(chunks))
    except Exception as error:
        raise HTTPException(
            status_code=500, detail=f"Failed to index PDF: {error}"
        ) from error


@app.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest):
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    try:
        config = {"configurable": {"thread_id": payload.thread_id}}
        result = app.state.rag_app.invoke({"question": question}, config=config)
    except Exception as error:
        raise HTTPException(
            status_code=500, detail=f"Agent execution failed: {error}"
        ) from error

    sources = [
        SourceItem(
            file=doc.metadata.get("file_name", "Unknown"),
            section=doc.metadata.get("h2") or doc.metadata.get("h1") or "General",
            chunk=doc.metadata.get("chunk_index", "N/A"),
            score=doc.metadata.get("rerank_score", "N/A"),
            preview=doc.page_content[:300] + "...",
        )
        for doc in result.get("documents", [])
    ]

    return ChatResponse(answer=result["generation"], sources=sources)