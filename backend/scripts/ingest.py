"""Rebuild the Chroma index from data/. Run after editing products or knowledge files."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.ai.index import build_index  # noqa: E402
from app.ai.llm import AIUnavailable, require_ollama  # noqa: E402

if __name__ == "__main__":
    try:
        require_ollama()
    except AIUnavailable as error:
        sys.exit(f"Cannot build the index: {error.code}. Is Ollama running, with both models pulled?")
    started = time.perf_counter()
    print(build_index(), f"in {time.perf_counter() - started:.0f}s")
