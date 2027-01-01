import re
from langchain_core.documents import Document
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)


def clean_markdown(text: str) -> str:
    """Removes excessive table padding and redundant whitespace."""
    # Collapse long table divider lines (e.g., |-------| -> |---|)
    text = re.sub(r"-{4,}", "---", text)
    # Collapse multiple spaces into a single space
    text = re.sub(r"[ \t]{2,}", " ", text)
    # Collapse 3+ consecutive newlines into 2
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_documents(
    documents: list[Document],
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
) -> list[Document]:
    """Cleans and splits Markdown documents by headers first, then by character count."""
    headers_to_split_on = [
        ("#", "h1"),
        ("##", "h2"),
        ("###", "h3"),
    ]

    markdown_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=headers_to_split_on,
        strip_headers=False,
    )

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )

    all_chunks: list[Document] = []

    for doc in documents:
        # Clean table padding before splitting
        cleaned_text = clean_markdown(doc.page_content)

        # Stage 1: Split by Markdown structure
        header_splits = markdown_splitter.split_text(cleaned_text)

        for split in header_splits:
            split.metadata = {**doc.metadata, **split.metadata}

        # Stage 2: Split oversized sections into uniform chunks
        final_chunks = text_splitter.split_documents(header_splits)

        for idx, chunk in enumerate(final_chunks):
            chunk.metadata["chunk_index"] = idx

        all_chunks.extend(final_chunks)

    return all_chunks