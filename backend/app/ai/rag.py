"""Question answering with citations built from retrieval, never from model text."""
import logging
import re
from collections.abc import Iterator

from llama_index.core.llms import ChatMessage

from ..catalog.repository import get_catalog
from ..config import get_settings
from ..text import has_arabic, numbers_in
from . import index, prompts
from .compare import comparison_text, products_to_compare
from .guard import guarded_sentences
from .llm import AIUnavailable, get_llm, llm_lock, require_ollama
from .safety import VET_MESSAGE, is_medical

log = logging.getLogger(__name__)

NO_ANSWER = {
    "ar": "لا أملك معلومات موثقة عن هذا السؤال. جرّب السؤال عن منتجات هريرة أو مكوناتها أو طريقة التقديم.",
    "en": "I don't have sourced information about that. Try asking about Horayra products, ingredients or feeding.",
}
CITATION = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")


def tidy_citations(text: str, count: int) -> str:
    """Remove citation numbers that point to no source."""

    def keep(match: re.Match[str]) -> str:
        valid = [n for n in re.findall(r"\d+", match[1]) if 1 <= int(n) <= count]
        return "".join(f"[{n}]" for n in valid)

    text = CITATION.sub(keep, text)
    # "[1] Some fact." reads better as "Some fact. [1]"
    if lead := re.match(r"\s*((?:\[\d+\]\s*)+)(?=\S)", text):
        body = text[lead.end() :]
        text = body if CITATION.search(body) else f"{body.rstrip()} {lead[1].strip()}{body[len(body.rstrip()):]}"
    return text


def data_caveats(text: str, hits: list[index.Hit], cited: list[int], locale: str) -> list[str]:
    """Notes for values that are not confirmed. Added by code, not left to the model."""
    notes, mentioned = [], numbers_in(text)
    for number in cited:
        product = get_catalog().get(hits[number - 1].metadata["product_id"])
        for value in (product.energy, *vars(product.analysis).values()) if product else ():
            if value.note and value.value in mentioned:
                notes.append(value.note.get(locale))
        if product and (note := product.ingredients.note.get(locale)) in hits[number - 1].text:
            notes.append(note)
    return list(dict.fromkeys(notes))


def answer(question: str) -> Iterator[dict]:
    """Yield events: sources, text (sentence by sentence), then done or error."""
    locale = "ar" if has_arabic(question) else "en"
    if is_medical(question):
        yield {"type": "text", "text": VET_MESSAGE[locale]}
        yield {"type": "done", "kind": "vet", "cited": []}
        return
    if products := products_to_compare(question):
        yield {"type": "sources", "sources": [
            {"number": i, "title": p.name.get(locale), "url": p.source_url.get(locale), "kind": "product",
             "excerpt": p.description.get(locale)} for i, p in enumerate(products, 1)]}
        yield {"type": "text", "text": comparison_text(products, locale)}
        yield {"type": "done", "kind": "quote", "cited": list(range(1, len(products) + 1)), "caveats": []}
        return
    try:
        require_ollama()
        settings = get_settings()
        with llm_lock:
            hits = index.retrieve(index.KNOWLEDGE, question, settings.rag_top_k, locale)
            # Weak extra matches only slow a small model down and distract it.
            best = max((h.score for h in hits), default=0)
            hits = [h for h in hits if h.score >= max(settings.rag_min_score, best - 0.08)]
            if not hits:
                yield {"type": "text", "text": NO_ANSWER[locale]}
                yield {"type": "done", "kind": "no_answer", "cited": []}
                return
            yield {
                "type": "sources",
                "sources": [
                    {"number": i, "title": h.metadata["title"], "url": h.metadata["url"],
                     "kind": h.metadata["kind"], "excerpt": h.text[:280]}
                    for i, h in enumerate(hits, 1)
                ],
            }
            if _quote_top(hits):
                # Schedules must be exact, so quote the guide instead of paraphrasing it.
                body = hits[0].text.split("\n", 1)[-1]
                yield {"type": "text", "text": f"{body} [1]"}
                yield {"type": "done", "kind": "quote", "cited": [1], "caveats": []}
                return
            yield from _generate(question, locale, hits)
    except AIUnavailable as error:
        yield {"type": "error", "code": error.code}
    except Exception:  # connection dropped or model crashed mid-answer
        log.exception("assistant failed")
        yield {"type": "error", "code": "ai_failed"}


def _quote_top(hits: list[index.Hit]) -> bool:
    """True when the best match is clearly a guide marked `verbatim: true`."""
    runner_up = hits[1].score if len(hits) > 1 else 0
    return bool(hits[0].metadata.get("verbatim")) and hits[0].score >= 0.4 and hits[0].score - runner_up >= 0.05


def _generate(question: str, locale: str, hits: list[index.Hit]) -> Iterator[dict]:
    language = prompts.LANGUAGE[locale]
    sources = "\n\n".join(f"[{i}] {h.text}" for i, h in enumerate(hits, 1))
    messages = [
        ChatMessage(role="system", content=prompts.RAG_SYSTEM),
        ChatMessage(
            role="user",
            content=prompts.RAG_USER.format(sources=sources, question=question, language=language),
        ),
    ]
    tokens = (chunk.delta or "" for chunk in get_llm().stream_chat(messages))
    full = ""
    for sentence in guarded_sentences(tokens, numbers_in(sources)):
        if is_medical(sentence):
            continue  # the model added a health claim of its own
        sentence = tidy_citations(sentence, len(hits))
        if not CITATION.sub("", sentence).strip() and full.rstrip().endswith(sentence.strip()):
            continue  # repeated citation mark
        full += sentence
        yield {"type": "text", "text": sentence}
    if not full.strip():
        yield {"type": "text", "text": NO_ANSWER[locale]}
        yield {"type": "done", "kind": "no_answer", "cited": []}
        return
    cited = sorted({int(n) for n in re.findall(r"\[(\d+)\]", full)})
    # With no usable citation, be open that every listed source was consulted.
    caveats = data_caveats(full, hits, cited or list(range(1, len(hits) + 1)), locale)
    yield {"type": "done", "kind": "answer", "cited": cited, "caveats": caveats}
