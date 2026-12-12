"""Checks generated text against the facts it was given, one sentence at a time."""
import re
from collections.abc import Iterable, Iterator

from ..text import has_foreign_script, numbers_in

_SENTENCE_END = re.compile(r"(?<=[.!?؟])\s+|\n+")


def supported(sentence: str, allowed: set[float]) -> bool:
    return not has_foreign_script(sentence) and numbers_in(sentence) <= allowed


def guarded_sentences(tokens: Iterable[str], allowed: set[float]) -> Iterator[str]:
    """Yield whole sentences; drop any with a number or script not in the sources."""
    buffer = ""
    for token in tokens:
        buffer += token
        while match := _first_break(buffer):
            sentence, buffer = buffer[: match.end()], buffer[match.end() :]
            if supported(sentence, allowed):
                yield sentence
    if buffer.strip() and supported(buffer, allowed):
        yield buffer


def _first_break(buffer: str) -> re.Match[str] | None:
    for match in _SENTENCE_END.finditer(buffer):
        # Keep list numbers ("1. ") attached to the sentence that follows them.
        is_list_number = re.fullmatch(r"\s*\d+[.)]?\s*", buffer[: match.end()])
        if not is_list_number and match.end() < len(buffer):
            return match
    return None
