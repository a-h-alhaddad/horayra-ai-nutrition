"""Semantic product search with a plain keyword fallback when Ollama is off."""
from ..catalog.repository import get_catalog
from ..catalog.schema import Product
from ..text import normalize
from . import index
from .llm import AIUnavailable, require_ollama


def semantic_search(query: str, limit: int = 5) -> list[tuple[Product, float]]:
    require_ollama()
    best: dict[str, float] = {}
    for hit in index.retrieve(index.PRODUCTS, query, top_k=16):
        product_id = hit.metadata["product_id"]
        best[product_id] = max(best.get(product_id, -1), hit.score)
    catalog = get_catalog()
    ranked = sorted(best.items(), key=lambda item: -item[1])
    return [(p, score) for pid, score in ranked if (p := catalog.get(pid))][:limit]


def keyword_search(query: str, limit: int = 5) -> list[tuple[Product, float]]:
    words = [w for w in normalize(query).split() if len(w) > 2]
    scored = []
    for product in get_catalog().all():
        text = normalize(index.product_text(product, "ar") + index.product_text(product, "en"))
        if hits := sum(word in text for word in words):
            scored.append((product, hits / len(words)))
    return sorted(scored, key=lambda item: -item[1])[:limit]


def search(query: str, limit: int = 5) -> dict:
    try:
        results, mode = semantic_search(query, limit), "semantic"
    except AIUnavailable:
        results, mode = keyword_search(query, limit), "keyword"
    return {
        "mode": mode,
        "results": [{"product": p, "score": round(score, 3)} for p, score in results],
    }
