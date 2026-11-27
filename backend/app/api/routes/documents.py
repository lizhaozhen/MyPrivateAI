from typing import List

from fastapi import APIRouter, File, UploadFile, status

from app.documents.schemas import DocumentResponse
from app.documents.service import add_pdf, list_documents, remove_document

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(file: UploadFile = File(...)) -> DocumentResponse:
    return await add_pdf(file)


@router.get("", response_model=List[DocumentResponse])
def get_documents() -> List[DocumentResponse]:
    return list_documents()


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: str) -> None:
    remove_document(document_id)
