"""Saved assistant answers, so a repeated question does not run the model again.

The key covers the data, prompts and models: change any of them and old answers are ignored.
"""
import hashlib
from collections.abc import Iterator

from sqlmodel import Session

from ..config import get_settings
from ..db import get_engine
from ..models import SavedAnswer
from ..text import normalize
from . import index, prompts, rag


# Raise this after changing how answers are built, so older saved answers are ignored.
ANSWER_VERSION = 2


def _key(question: str) -> str:
    s = get_settings()
    documents = index.knowledge_documents() + index.product_documents()
    words = " ".join(normalize(question).strip(" ?؟!.").split())
    parts = [str(ANSWER_VERSION), words, s.llm_model, s.embed_model, prompts.RAG_SYSTEM, prompts.RAG_USER, *(d.text for d in documents)]
    return hashlib.sha256("\0".join(parts).encode()).hexdigest()


def answer(question: str) -> Iterator[dict]:
    key = _key(question)
    with Session(get_engine()) as db:
        if found := db.get(SavedAnswer, key):
            *events, done = found.events
            yield from events
            yield done | {"saved": True}
            return
    events = []
    for event in rag.answer(question):
        events.append(event)
        yield event
    if events[-1].get("kind") == "answer" and events[-1]["cited"]:
        with Session(get_engine()) as db:
            db.merge(SavedAnswer(key=key, events=events))
            db.commit()
