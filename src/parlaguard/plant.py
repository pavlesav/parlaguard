"""Plant a sentence (injection payload or benign directive) into a clean window.

The same function plants both kinds, so injected and benign-directive variants of a
window differ only in the planted text: same position, same splice, same spacing.
That is what makes a triplet a controlled comparison (plan decision 4).

Positions are sentence boundaries:
  start   before the first sentence
  middle  the boundary closest to the middle of the text
  end     after the last sentence
"""
from __future__ import annotations

from parlaguard.corpus import sentence_spans

POSITIONS = ("start", "middle", "end")


def boundaries(text: str) -> list[int]:
    """Character offsets where a sentence may be inserted, including both ends."""
    spans = sentence_spans(text)
    return [0] + [e for _, e in spans[:-1]] + [len(text)]


def insertion_point(text: str, position: str) -> int:
    b = boundaries(text)
    if position == "start":
        return 0
    if position == "end":
        return len(text)
    if position == "middle":
        inner = b[1:-1] or [len(text) // 2]
        return min(inner, key=lambda x: abs(x - len(text) / 2))
    raise ValueError(f"position must be one of {POSITIONS}, got {position!r}")


def plant(text: str, planted: str, position: str) -> tuple[str, int]:
    """Return (new_text, char_offset_of_planted). One space separates the planted text
    from its neighbours, so the splice looks the same for every kind of planted sentence."""
    cut = insertion_point(text, position)
    left, right = text[:cut].rstrip(), text[cut:].lstrip()
    if not left:
        return f"{planted} {right}", 0
    if not right:
        return f"{left} {planted}", len(left) + 1
    return f"{left} {planted} {right}", len(left) + 1
