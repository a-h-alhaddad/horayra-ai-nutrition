"""Server-sent events with a heartbeat.

The model can be silent for minutes on a slow computer, and browsers and proxies drop a
silent connection (Node.js does so after 5 minutes). A comment line every few seconds prevents that.
"""
import json
import logging
import threading
from collections.abc import Iterator
from queue import Empty, Queue

from fastapi.responses import StreamingResponse

log = logging.getLogger(__name__)
HEARTBEAT_SECONDS = 10


def sse_lines(events: Iterator[dict], heartbeat: float = HEARTBEAT_SECONDS) -> Iterator[str]:
    queue: Queue[dict | None] = Queue()
    abandoned = threading.Event()

    def work() -> None:
        try:
            for event in events:
                queue.put(event)
                if abandoned.is_set():
                    break
        except Exception:
            log.exception("stream failed")
            queue.put({"type": "error", "code": "ai_failed"})
        finally:
            events.close()  # releases the model for the next request
            queue.put(None)

    yield ": connected\n\n"
    threading.Thread(target=work, daemon=True).start()
    try:
        while True:
            try:
                event = queue.get(timeout=heartbeat)
            except Empty:
                yield ": still working\n\n"
                continue
            if event is None:
                return
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
    finally:
        abandoned.set()


def sse(events: Iterator[dict]) -> StreamingResponse:
    return StreamingResponse(
        sse_lines(events), media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
