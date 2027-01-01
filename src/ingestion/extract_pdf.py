from pathlib import Path

from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions, TableFormerMode
from docling.document_converter import DocumentConverter, PdfFormatOption
from langchain_core.documents import Document

# Initialize once at the module level so models load only once
pipeline_options = PdfPipelineOptions()
pipeline_options.do_ocr = False  # NASA handbook is digital text; OCR is unnecessary
pipeline_options.do_table_structure = True
pipeline_options.table_structure_options.mode = TableFormerMode.FAST

converter = DocumentConverter(
    format_options={
        InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
    }
)

def extract_pdf(file_path: str | Path) -> list[Document]:
    # 1. Validate the PDF path (using the passed-in argument)
    pdf_path = Path(file_path)

    if not pdf_path.exists():
        raise FileNotFoundError(f"File not found: {pdf_path}")

    if not pdf_path.is_file():
        raise ValueError(f"Path is not a file: {pdf_path}")

    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError("The provided file is not a PDF.")

    try:
        # 2. Convert PDF into Docling document using the global converter
        result = converter.convert(str(pdf_path))
        docling_document = result.document

        # 3. Extract document metadata
        metadata = {
            "source": str(pdf_path.resolve()),
            "file_name": pdf_path.name,
            "total_pages": len(docling_document.pages),
        }

        # 4. Export structured document content as Markdown
        markdown_content = docling_document.export_to_markdown()

        # 5. Create LangChain Document
        document = Document(
            page_content=markdown_content,
            metadata=metadata
        )

        return [document]

    except Exception as error:
        raise RuntimeError(
            f"Unable to process PDF: {pdf_path}"
        ) from error