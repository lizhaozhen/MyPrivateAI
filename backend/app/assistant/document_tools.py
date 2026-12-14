"""Assistant tool that searches the user's indexed documents for passages to cite."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.assistant.tools import AssistantContext, Tool
from app.rag.service import format_references, make_citations
from app.retrieval.vector_store import search_chunks

PASSAGE_LIMIT = 5


class SearchArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)] = Field(
        description="What to look for in the documents, in the user's words.")


def search_documents(context: AssistantContext, arguments: SearchArguments) -> str:
    chunks = search_chunks(context.customer_id, arguments.query, PASSAGE_LIMIT) if context.customer_id else []
    if not chunks:
        return "No indexed document passages matched. Tell the user to index a PDF in Documents first if needed."
    start = len(context.citations) + 1
    context.citations.extend(make_citations(chunks))
    return ("Answer only from these passages and cite them with their bracket numbers, such as [1].\n\n"
            + format_references(chunks, start))


DOCUMENT_TOOLS = [
    Tool("search_documents",
         "Search the user's indexed PDFs, such as statements, bills and contracts, for passages that answer a question.",
         SearchArguments, "read", search_documents),
]
