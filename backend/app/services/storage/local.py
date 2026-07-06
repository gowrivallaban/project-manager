"""Local filesystem storage (dev / Docker volume)."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import BinaryIO


class LocalStorage:
    def __init__(self, base_path: str) -> None:
        self.base = Path(base_path).resolve()
        self.base.mkdir(parents=True, exist_ok=True)

    def _resolved(self, key: str) -> Path:
        # Guard against path traversal: the resolved path must stay under base.
        target = (self.base / key).resolve()
        if not target.is_relative_to(self.base):
            raise ValueError(f"Refusing to access path outside storage root: {key!r}")
        return target

    def save(self, fileobj: BinaryIO, key: str, content_type: str) -> None:  # noqa: ARG002
        target = self._resolved(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("wb") as out:
            shutil.copyfileobj(fileobj, out)

    def open(self, key: str) -> BinaryIO:
        return self._resolved(key).open("rb")

    def delete(self, key: str) -> None:
        target = self._resolved(key)
        if target.exists():
            target.unlink()
