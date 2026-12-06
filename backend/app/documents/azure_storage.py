import os
from functools import lru_cache
from pathlib import Path

from azure.core.exceptions import AzureError, ResourceNotFoundError
from azure.storage.blob import ContainerClient, ContentSettings

from app.core.config import BLOB_ACCOUNT_URL, BLOB_CONTAINER


class AzurePdfStorage:
    def __init__(self, container: ContainerClient) -> None:
        self.container = container

    def save(self, name: str, source: Path) -> None:
        try:
            with source.open("rb") as contents:
                self.container.upload_blob(
                    name, contents, content_settings=ContentSettings(content_type="application/pdf")
                )
        except AzureError as error:
            raise OSError("Could not save PDF to Azure Blob Storage.") from error

    def materialize(self, name: str, target: Path) -> Path:
        try:
            with target.open("wb") as contents:
                self.container.download_blob(name).readinto(contents)
        except AzureError as error:
            raise OSError("Could not read PDF from Azure Blob Storage.") from error
        return target

    def delete(self, name: str) -> None:
        try:
            self.container.delete_blob(name)
        except ResourceNotFoundError:
            pass
        except AzureError as error:
            raise OSError("Could not delete PDF from Azure Blob Storage.") from error

    def check(self) -> None:
        try:
            self.container.get_container_properties()
        except AzureError as error:
            raise OSError("Could not access the configured Azure Blob container.") from error


@lru_cache
def azure_pdf_storage() -> AzurePdfStorage:
    from azure.identity import DefaultAzureCredential

    if not BLOB_ACCOUNT_URL.startswith("https://") or not BLOB_CONTAINER:
        raise ValueError("Set the HTTPS MYPRIVATEAI_BLOB_ACCOUNT_URL and MYPRIVATEAI_BLOB_CONTAINER.")
    credential = DefaultAzureCredential(managed_identity_client_id=os.getenv("AZURE_CLIENT_ID"))
    return AzurePdfStorage(ContainerClient(
        BLOB_ACCOUNT_URL, BLOB_CONTAINER, credential=credential,
        connection_timeout=5, read_timeout=10, retry_total=1,
    ))
