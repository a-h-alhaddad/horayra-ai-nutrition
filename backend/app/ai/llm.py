"""Local model factory. This is the only file that knows the provider is Ollama."""
import logging
import threading
import time
from functools import lru_cache

import httpx
from llama_index.core.llms import ChatMessage
from llama_index.embeddings.ollama import OllamaEmbedding
from llama_index.llms.ollama import Ollama

from ..config import get_settings

log = logging.getLogger(__name__)

# One generation at a time: this is meant to run on a small CPU-only machine.
llm_lock = threading.Lock()


class AIUnavailable(Exception):
    """code: ollama_offline | model_missing | index_missing"""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


@lru_cache
def get_llm() -> Ollama:
    s = get_settings()
    return Ollama(
        model=s.llm_model,
        base_url=s.ollama_base_url,
        temperature=0.1,
        context_window=s.llm_context_window,
        request_timeout=s.llm_timeout_seconds,
        keep_alive=s.llm_keep_alive,
        additional_kwargs={"num_predict": s.llm_max_tokens},
    )


@lru_cache
def get_embedder() -> OllamaEmbedding:
    s = get_settings()
    # Prompt prefixes used by EmbeddingGemma for retrieval; other models need none.
    gemma = s.embed_model.startswith("embeddinggemma")
    return OllamaEmbedding(
        model_name=s.embed_model,
        base_url=s.ollama_base_url,
        keep_alive=s.llm_keep_alive,
        query_instruction="task: search result | query:" if gemma else None,
        text_instruction="title: none | text:" if gemma else None,
    )


def ollama_status() -> dict:
    s = get_settings()
    try:
        reply = httpx.get(f"{s.ollama_base_url}/api/tags", timeout=3)
        reply.raise_for_status()
        names = {m["name"].removesuffix(":latest") for m in reply.json().get("models", [])}
    except (httpx.HTTPError, ValueError):
        return {"online": False, "missing_models": []}
    wanted = [s.llm_model, s.embed_model]
    return {"online": True, "missing_models": [m for m in wanted if m.removesuffix(":latest") not in names]}


def require_ollama() -> None:
    status = ollama_status()
    if not status["online"]:
        raise AIUnavailable("ollama_offline")
    if status["missing_models"]:
        raise AIUnavailable("model_missing")


def warm_up(system_prompt: str) -> None:
    """Load both models and read the assistant's fixed prompt now, not during the first question."""
    started = time.perf_counter()
    try:
        require_ollama()
        with llm_lock:
            get_embedder().get_query_embedding("warm up")
            messages = [ChatMessage(role="system", content=system_prompt), ChatMessage(role="user", content="Hi")]
            reply = get_llm().stream_chat(messages)
            next(iter(reply), None)  # one word is enough
            reply.close()
        print(f"AI ready in {time.perf_counter() - started:.0f}s", flush=True)
    except AIUnavailable as error:
        print(f"AI is off: {error.code}", flush=True)
    except Exception:
        log.exception("warm-up failed")
