"""Builds and queries the Chroma collections through LlamaIndex."""
import math
from dataclasses import dataclass
from functools import lru_cache

import chromadb
import frontmatter
from llama_index.core import Document, StorageContext, VectorStoreIndex
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.vector_stores import ExactMatchFilter, MetadataFilters
from llama_index.vector_stores.chroma import ChromaVectorStore

from ..catalog.repository import get_catalog
from ..catalog.schema import Product, SourcedValue
from ..config import get_settings
from .llm import AIUnavailable, get_embedder

KNOWLEDGE = "knowledge"
PRODUCTS = "products"
LOCALES = ("ar", "en")


@dataclass(frozen=True)
class Hit:
    text: str
    score: float  # cosine similarity
    metadata: dict


@lru_cache
def get_chroma() -> chromadb.ClientAPI:
    return chromadb.PersistentClient(
        path=str(get_settings().storage_path / "chroma"),
        settings=chromadb.Settings(anonymized_telemetry=False),
    )


def value_text(item: SourcedValue, locale: str) -> str:
    text = f"{item.value:g}{item.unit if item.unit == '%' else ' ' + item.unit}"
    return f"{text} ({item.note.get(locale)})" if item.note else text


def product_parts(p: Product, locale: str) -> list[tuple[str, str]]:
    """(topic, text) passages. Small ones, because reading long sources is the slowest step on a CPU.

    Each passage names the product, and doubtful values carry their caveat with them.
    """
    comma = "، " if locale == "ar" else ", "
    name, a = p.name.get(locale), p.analysis
    key = comma.join(i.get(locale) for i in p.key_ingredients)
    benefits = comma.join(p.benefits.get(locale))
    notes = " ".join(note.get(locale) for note in p.data_notes)
    if locale == "ar":
        about = f"{name}. {p.tagline.ar}. {p.description.ar} المميزات: {benefits}."
        if p.line == "care":
            about += " منتج من خط العناية: استشر الطبيب البيطري قبل استخدامه لمشكلة صحية."
        return [
            ("نبذة", about),
            ("التحليل الغذائي", f"{name}، التحليل الغذائي: بروتين {value_text(a.protein, locale)}، "
             f"دهون {value_text(a.fat, locale)}، ألياف {value_text(a.fiber, locale)}، رماد {value_text(a.ash, locale)}."),
            ("الطاقة", f"{name}، السعرات والطاقة: {value_text(p.energy, locale)}."),
            ("المكونات", f"{name}، مكونات مميزة: {key}. المكونات: "
             f"{p.ingredients.text.ar if p.ingredients.text else 'غير متوفرة'}. {p.ingredients.note.ar}"),
            ("الأحجام", f"{name}، الأحجام المتوفرة: {comma.join(p.sizes)}. {notes}".strip()),
        ]
    about = f"{name}. {p.tagline.en}. {p.description.en} Benefits: {benefits}."
    if p.line == "care":
        about += " Care Line product: ask a veterinarian before using it for a health concern."
    return [
        ("overview", about),
        ("nutrition analysis", f"{name}, nutrition analysis: protein {value_text(a.protein, locale)}, "
         f"fat {value_text(a.fat, locale)}, fiber {value_text(a.fiber, locale)}, ash {value_text(a.ash, locale)}."),
        ("calories", f"{name}, calories and energy: {value_text(p.energy, locale)}."),
        ("ingredients", f"{name}, highlighted ingredients: {key}. Ingredients: "
         f"{p.ingredients.text.en if p.ingredients.text else 'not available'}. {p.ingredients.note.en}"),
        ("sizes", f"{name}, available sizes: {comma.join(p.sizes)}. {notes}".strip()),
    ]


def product_text(p: Product, locale: str) -> str:
    return "\n".join(text for _, text in product_parts(p, locale))


def search_text(p: Product, locale: str) -> str:
    """Only what sets a product apart. Full sheets look alike and blur the search ranking."""
    return f"{p.name.get(locale)}. {p.description.get(locale)} {'. '.join(p.benefits.get(locale))}."


def _document(doc_id: str, text: str, metadata: dict) -> Document:
    keys = list(metadata)
    return Document(
        doc_id=doc_id,
        text=text,
        metadata=metadata,
        excluded_embed_metadata_keys=keys,
        excluded_llm_metadata_keys=keys,
    )


def _product_document(p: Product, locale: str, topic: str, text: str) -> Document:
    title = f"{p.name.get(locale)}: {topic}" if topic else p.name.get(locale)
    return _document(
        f"product-{p.id}-{locale}-{topic}", text,
        {"lang": locale, "title": title, "url": p.source_url.get(locale),
         "kind": "product", "product_id": p.id, "verbatim": False},
    )


def product_documents() -> list[Document]:
    """What the assistant reads: one passage per product and topic."""
    return [_product_document(p, locale, topic, text)
            for p in get_catalog().all() for locale in LOCALES for topic, text in product_parts(p, locale)]


def search_documents() -> list[Document]:
    """What product search compares: one passage per product."""
    return [_product_document(p, locale, "", search_text(p, locale))
            for p in get_catalog().all() for locale in LOCALES]


def knowledge_documents() -> list[Document]:
    documents = []
    for locale in LOCALES:
        for path in sorted((get_settings().data_dir / "knowledge" / locale).glob("*.md")):
            post = frontmatter.load(str(path), encoding="utf-8")
            documents.append(
                _document(
                    f"guide-{path.stem}-{locale}",
                    f"{post['title']}\n{post.content}",
                    {"lang": locale, "title": post["title"], "url": post["source_url"],
                     "kind": str(post["status"]), "product_id": "", "verbatim": bool(post.get("verbatim"))},
                )
            )
    return documents


def build_index() -> dict[str, int]:
    """Embed everything first, then replace the vectors, so a failure keeps the old index."""
    counts = {}
    for name, documents in {
        PRODUCTS: search_documents(),
        KNOWLEDGE: knowledge_documents() + product_documents(),
    }.items():
        nodes = SentenceSplitter(chunk_size=700, chunk_overlap=60).get_nodes_from_documents(documents)
        texts = [n.get_content() for n in nodes]
        for node, vector in zip(nodes, get_embedder().get_text_embedding_batch(texts), strict=True):
            node.embedding = vector
        collection = get_chroma().get_or_create_collection(name, metadata={"hnsw:space": "cosine"})
        old = collection.get(include=[])["ids"]
        context = StorageContext.from_defaults(vector_store=ChromaVectorStore(chroma_collection=collection))
        VectorStoreIndex(nodes, storage_context=context, embed_model=get_embedder())
        if old:
            collection.delete(ids=old)  # outdated vectors only
        counts[name] = collection.count()
    return counts


def index_count() -> int:
    try:
        return get_chroma().get_collection(KNOWLEDGE).count()
    except Exception:  # Chroma raises different types per version when it is missing
        return 0


def retrieve(name: str, query: str, top_k: int, locale: str | None = None) -> list[Hit]:
    if index_count() == 0:
        raise AIUnavailable("index_missing")
    store = ChromaVectorStore(chroma_collection=get_chroma().get_collection(name))
    index = VectorStoreIndex.from_vector_store(store, embed_model=get_embedder())
    filters = MetadataFilters(filters=[ExactMatchFilter(key="lang", value=locale)]) if locale else None
    results = index.as_retriever(similarity_top_k=top_k, filters=filters).retrieve(query)
    # ChromaVectorStore reports exp(-distance); turn it back into cosine similarity.
    return [Hit(r.node.get_content(), 1 + math.log(r.score or 1e-9), r.node.metadata) for r in results]
