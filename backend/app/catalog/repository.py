"""Catalogue access. Swap JsonCatalog for an ERP or shop API by implementing Catalog."""
import json
from functools import lru_cache
from pathlib import Path
from typing import Protocol

from ..config import get_settings
from .schema import Product


class Catalog(Protocol):
    def all(self) -> list[Product]: ...

    def get(self, product_id: str) -> Product | None: ...


class JsonCatalog:
    def __init__(self, path: Path):
        rows = json.loads(path.read_text(encoding="utf-8"))
        self._products = {row["id"]: Product.model_validate(row) for row in rows}

    def all(self) -> list[Product]:
        return list(self._products.values())

    def get(self, product_id: str) -> Product | None:
        return self._products.get(product_id)


@lru_cache
def get_catalog() -> Catalog:
    return JsonCatalog(get_settings().data_dir / "products.json")
