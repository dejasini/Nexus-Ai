from typing import Annotated, TypedDict

from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from langchain_core.messages import AIMessage, AnyMessage, HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field
import re

from retrieval.hybrid_retrieval import HybridRetriever

load_dotenv()

llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0)
retriever = HybridRetriever()


# 1. Define the Agent State
class AgentState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    question: str
    search_query: str
    documents: list[Document]
    generation: str
    retries: int



# Structured output schema for Corrective Retrieval grading
class DocumentGrade(BaseModel):
    is_relevant: bool = Field(
        description="True if the document contains information useful to answer the question, False otherwise."
    )

def contextualize_query_node(state: AgentState) -> dict:
    history = state.get("messages", [])
    if not history:
        # Turn 1: skip extra LLM call
        return {"search_query": state["question"], "documents": [], "retries": 0}

    recent = history[-6:]  # Last 3 user/assistant turns to limit token usage
    history_text = "\n".join(
        f"{'User' if isinstance(m, HumanMessage) else 'Assistant'}: {m.content}"
        for m in recent
    )

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "Given the conversation history and the user's latest question, rewrite the latest "
            "question into a standalone search question that can be understood without the history. "
            "Do not answer the question or invent extra requirements. "
            "If it is already standalone, return it unchanged.",
        ),
        ("human", "History:\n{history}\n\nLatest question: {question}"),
    ])
    standalone = (prompt | llm).invoke({
        "history": history_text,
        "question": state["question"],
    }).content.strip()

    print(f"\n[MEMORY] '{state['question']}' -> '{standalone}'")
    return {"search_query": standalone, "documents": [], "retries": 0}

# 2. Define Graph Nodes
def retrieve_node(state: AgentState) -> dict:
    docs = retriever.retrieve(state["question"], top_k=8)
    print(f"\n[RETRIEVE] Query: {state['question']}")
    for doc in docs:
        print(
            f"  - Chunk {doc.metadata.get('chunk_index')} | "
            f"Score: {doc.metadata.get('rerank_score')} | "
            f"Section: {doc.metadata.get('h2') or doc.metadata.get('h1') or 'General'}"
        )
    return {"documents": docs}


def grade_documents_node(state: AgentState) -> dict:
    grader = llm.with_structured_output(DocumentGrade)
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "You are a relevance grader for a technical RAG system. "
            "Return True if the document chunk helps answer ANY PART of the question—"
            "including defining just one term in a comparison question (for example, only PDR or only CDR), "
            "or containing relevant text inside a Markdown table row. "
            "Return False only if the chunk is unrelated or just a Table of Contents entry.",
        ),
        ("human", "Question: {question}\n\nSection: {section}\nDocument:\n{document}"),
    ])
    chain = prompt | grader

    relevant_docs = []
    print("[GRADE]")
    for doc in state["documents"]:
        section = doc.metadata.get("h2") or doc.metadata.get("h1") or "General"
        result = chain.invoke({
            "question": state["question"],
            "section": section,
            "document": doc.page_content,
        })
        status = "KEEP" if result.is_relevant else "DROP"
        print(f"  - Chunk {doc.metadata.get('chunk_index')} ({section}): {status}")
        if result.is_relevant:
            relevant_docs.append(doc)

    return {"documents": relevant_docs}


def rewrite_query_node(state: AgentState) -> dict:
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "Simplify the user's question into a short keyword query using standard technical terms. "
            "Do not invent extra criteria, sub-topics, or requirements. Return only the query text.",
        ),
        ("human", "Original question: {question}"),
    ])
    rewritten = (prompt | llm).invoke({"question": state["question"]}).content.strip()
    print(f"[REWRITE] '{state['question']}' -> '{rewritten}'")
    return {
        "question": rewritten,
        "retries": state.get("retries", 0) + 1,
    }

def generate_node(state: AgentState) -> dict:
    context_blocks = []
    for i, doc in enumerate(state["documents"], 1):
        source = doc.metadata.get("file_name", "Unknown")
        section = doc.metadata.get("h2") or doc.metadata.get("h1") or "General"
        chunk_id = doc.metadata.get("chunk_index", "N/A")
        context_blocks.append(
            f"[{i}] Source: {source} | Section: {section} | Chunk: {chunk_id}\n{doc.page_content}"
        )

    context = "\n\n---\n\n".join(context_blocks)

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "You are Nexus AI, an enterprise document assistant. Answer the question using ONLY the provided context. "
            "Cite your sources inline using bracketed numbers like [1], [2]. "
            "At the end of your answer, list the cited sources with their file name and section. "
            "If the context does not contain the answer, state that clearly."
            "Cite sources using ONLY plain ASCII brackets like [1] or [2] — never use unicode brackets or line numbers like 【1†L1-L3】.",
        ),
        ("human", "Context:\n{context}\n\nQuestion: {question}"),
    ])

    
    response = (prompt | llm).invoke({"context": context, "question": state["question"]})
    cleaned_answer = re.sub(r"【(\d+)†[^】]*】", r"[\1]", response.content)  # <-- ADD
    return {"generation": cleaned_answer}
    


# 3. Routing Logic for Corrective Retrieval
def decide_next_step(state: AgentState) -> str:
    if state["documents"]:
        return "generate"
    if state.get("retries", 0) >= 2:
        return "generate"  # Stop retrying after 2 attempts to prevent infinite loops
    return "rewrite_query"


# 4. Build and Compile the Graph
def build_rag_graph(checkpointer=None):
    workflow = StateGraph(AgentState)

    workflow.add_node("contextualize", contextualize_query_node)
    workflow.add_node("retrieve", retrieve_node)
    workflow.add_node("grade_documents", grade_documents_node)
    workflow.add_node("rewrite_query", rewrite_query_node)
    workflow.add_node("generate", generate_node)

    workflow.add_edge(START, "contextualize")
    workflow.add_edge("contextualize", "retrieve")
    workflow.add_edge("retrieve", "grade_documents")
    workflow.add_conditional_edges(
        "grade_documents",
        decide_next_step,
        {
            "generate": "generate",
            "rewrite_query": "rewrite_query",
        },
    )
    workflow.add_edge("rewrite_query", "retrieve")
    workflow.add_edge("generate", END)

    memory = checkpointer if checkpointer is not None else InMemorySaver()
    return workflow.compile(checkpointer=memory)