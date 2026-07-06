"""Storage key layout (file-type prefixes) + local path-traversal guard."""

import io

import pytest

from app.core.config import get_config
from app.services.storage.base import build_key, extension_of
from app.services.storage.local import LocalStorage


def test_extension_of():
    assert extension_of("Diagram.PNG") == "png"
    assert extension_of("no_ext") == ""


def test_build_key_uses_yaml_prefix_for_type():
    cfg = get_config()
    prefixes = cfg.storage.file_type_prefixes
    key = build_key(cfg, project_id=7, intent_id=3, diagram_level="C2", filename="context.png")
    assert key.startswith(prefixes["png"])
    assert "/project-7/intent-3/C2/" in key


def test_build_key_falls_back_to_default_prefix():
    cfg = get_config()
    key = build_key(cfg, project_id=1, intent_id=1, diagram_level="C1", filename="weird.xyz")
    assert key.startswith(cfg.storage.file_type_prefixes["default"])


def test_local_storage_blocks_traversal(tmp_path):
    store = LocalStorage(base_path=str(tmp_path))
    with pytest.raises(ValueError):
        store.save(io.BytesIO(b"x"), "../escape.txt", "text/plain")


def test_local_storage_roundtrip(tmp_path):
    store = LocalStorage(base_path=str(tmp_path))
    store.save(io.BytesIO(b"hello"), "diagrams/images/a.png", "image/png")
    with store.open("diagrams/images/a.png") as fh:
        assert fh.read() == b"hello"
