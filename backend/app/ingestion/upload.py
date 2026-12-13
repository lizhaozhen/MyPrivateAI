from pathlib import Path

from fastapi import UploadFile

from app.core.config import MAX_UPLOAD_MB
from app.core.errors import PayloadTooLargeError, UnsupportedFileError

MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024


async def save_pdf_upload(upload: UploadFile, target: Path) -> int:
    size_bytes = 0
    prefix = bytearray()
    with target.open("wb") as output:
        while chunk := await upload.read(1024 * 1024):
            size_bytes += len(chunk)
            if size_bytes > MAX_UPLOAD_BYTES:
                raise PayloadTooLargeError("PDF exceeds the configured upload limit.")
            prefix.extend(chunk[: max(0, 1024 - len(prefix))])
            output.write(chunk)
    if b"%PDF-" not in prefix:
        raise UnsupportedFileError("The uploaded file is not a valid PDF.")
    return size_bytes
