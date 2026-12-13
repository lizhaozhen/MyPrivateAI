"""PDF storage implementations with a temporary local file for parsing."""

from pathlib import Path
from shutil import copyfile
from tempfile import NamedTemporaryFile
from typing import Protocol


class PdfStorage(Protocol):
    def save(self, name: str, source: Path) -> None: ...
    def materialize(self, name: str, target: Path) -> Path: ...
    def delete(self, name: str) -> None: ...
    def check(self) -> None: ...


class LocalPdfStorage:
    def __init__(self, directory: Path) -> None:
        self.directory = directory

    def save(self, name: str, source: Path) -> None:
        self.check()
        with NamedTemporaryFile(dir=self.directory, delete=False) as pending:
            target = Path(pending.name)
        try:
            copyfile(source, target)
            target.replace(self.directory / name)
        finally:
            target.unlink(missing_ok=True)

    def materialize(self, name: str, target: Path) -> Path:
        return self.directory / name

    def delete(self, name: str) -> None:
        (self.directory / name).unlink(missing_ok=True)

    def check(self) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)
