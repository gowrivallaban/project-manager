"""Storage adapter: local filesystem (dev) or S3 (prod), chosen in YAML.

Uploads are keyed by file type per storage.file_type_prefixes, so artifacts
land in bucket "folders" by type (diagrams/images, documents/pdf, ...).
"""

from __future__ import annotations

import re
import uuid
from functools import lru_cache
from typing import BinaryIO, Protocol

from app.core.config import AppConfig, get_config

_SLUG_RE = re.compile(r"[^a-zA-Z0-9._-]+")


class StorageAdapter(Protocol):
    def save(self, fileobj: BinaryIO, key: str, content_type: str) -> None: ...
    def open(self, key: str) -> BinaryIO: ...
    def delete(self, key: str) -> None: ...


def _slugify(filename: str) -> str:
    slug = _SLUG_RE.sub("-", filename.strip()).strip("-")
    return slug or "file"


def extension_of(filename: str) -> str:
    return filename.rsplit(".", 1)[-1].lower() if "." in filename else ""


def build_key(
    cfg: AppConfig, *, project_id: int, intent_id: int, diagram_level: str, filename: str
) -> str:
    """{prefix_for_ext}/project-{pid}/intent-{iid}/{level}/{uuid8}-{slug}"""
    ext = extension_of(filename)
    prefixes = cfg.storage.file_type_prefixes
    prefix = prefixes.get(ext, prefixes["default"])
    token = uuid.uuid4().hex[:8]
    return (
        f"{prefix}/project-{project_id}/intent-{intent_id}/"
        f"{diagram_level}/{token}-{_slugify(filename)}"
    )


@lru_cache(maxsize=1)
def get_storage() -> StorageAdapter:
    cfg = get_config()
    if cfg.storage.mode == "s3":
        from app.services.storage.s3 import S3Storage

        return S3Storage(bucket=cfg.storage.s3.bucket, region=cfg.storage.s3.region)
    from app.services.storage.local import LocalStorage

    return LocalStorage(base_path=cfg.storage.local.base_path)
