"""Slow answers must not lose the connection, and repeated ones must not run the model."""
import time

from app.ai import saved
from app.api.streaming import sse_lines
from app.db import init_db


def test_silence_is_filled_with_heartbeats():
    def slow():
        time.sleep(0.2)
        yield {"type": "done"}

    lines = list(sse_lines(slow(), heartbeat=0.05))
    assert lines[0].startswith(":") and lines.count(": still working\n\n") >= 2
    assert lines[-1] == 'data: {"type": "done"}\n\n'


def test_a_crash_is_reported_and_the_stream_ends():
    def broken():
        yield {"type": "text", "text": "a"}
        raise RuntimeError

    assert "ai_failed" in list(sse_lines(broken()))[-1]


def test_leaving_the_page_frees_the_model():
    closed = []

    def endless():
        try:
            while True:
                time.sleep(0.01)
                yield {"type": "text"}
        finally:
            closed.append(True)

    lines = sse_lines(endless())
    next(lines), next(lines)
    lines.close()
    time.sleep(0.2)
    assert closed


def test_repeated_question_is_answered_from_storage(monkeypatch):
    init_db()
    calls = []

    def fake(question):
        calls.append(question)
        yield {"type": "text", "text": "No soy. [1]"}
        yield {"type": "done", "kind": "answer", "cited": [1]}

    monkeypatch.setattr(saved.rag, "answer", fake)
    first, second = list(saved.answer("Any soy?")), list(saved.answer("  any SOY "))
    assert len(calls) == 1 and first[0] == second[0] and second[-1]["saved"]
    monkeypatch.setattr(saved.prompts, "RAG_SYSTEM", "changed")
    list(saved.answer("Any soy?"))
    assert len(calls) == 2


def test_failed_answers_are_not_saved(monkeypatch):
    init_db()
    monkeypatch.setattr(saved.rag, "answer", lambda _: iter([{"type": "error", "code": "ai_failed"}]))
    for _ in range(2):
        assert list(saved.answer("a failing question"))[-1]["type"] == "error"
