"""Newline-delimited chunking for streamed TTS text.

Incoming text is held until a newline arrives. Each newline ends one piece and is
kept at the end of that piece. Text without a newline remains held until a later
newline or until the request is drained. Timing and playback reports are accepted
for compatibility with the TTS pipeline but do not trigger cuts.
"""
from collections.abc import Callable
import time


class ClauseChunker:
    """Cut streamed text only at newline boundaries.

    The constructor keeps the former threshold arguments because the pipeline passes
    them from configuration. They are intentionally ignored by this newline-only
    implementation.
    """

    def __init__(
        self,
        first_piece_words: int = 4,
        first_piece_deadline_ms: int = 600,
        later_piece_words: int = 12,
        unplayed_margin_ms: int = 1000,
        mark_min_words: int = 3,
        word_grace_ms: int = 250,
        clock: Callable[[], float] = time.monotonic,
    ):
        del (first_piece_words, first_piece_deadline_ms, later_piece_words,
             unplayed_margin_ms, mark_min_words, word_grace_ms, clock)
        self._held = ""
        self._play_cursor: float | None = None

    def feed(self, text: str, now: float | None = None) -> None:
        """Append one incoming text frame. ``now`` is ignored."""
        del now
        self._held += text

    def record_audio(self, duration_s: float, now: float | None = None) -> None:
        """Accept playback reports for compatibility; they never trigger a cut."""
        del now
        if duration_s < 0:
            raise ValueError("duration_s must not be negative")
        if duration_s > 0:
            self._play_cursor = (self._play_cursor or 0.0) + duration_s

    def poll(self, now: float | None = None) -> list[str]:
        """Return all complete newline-terminated pieces, preserving each newline."""
        del now
        pieces: list[str] = []
        while True:
            cut = self._held.find("\n")
            if cut < 0:
                return pieces
            cut += 1
            pieces.append(self._held[:cut])
            self._held = self._held[cut:]

    def next_deadline(self, now: float | None = None) -> float | None:
        """Newline mode has no time-based cut; return no deadline."""
        del now
        return None

    def drain(self, keep_unspoken: bool = False) -> list[str]:
        """Return remaining tail as the final piece on request completion/flush."""
        del keep_unspoken
        if not self._held:
            return []
        tail, self._held = self._held, ""
        return [tail]

    def unplayed_estimate(self, now: float | None = None) -> float:
        """Playback state no longer affects newline-delimited cuts."""
        del now
        return 0.0

    @property
    def held_text(self) -> str:
        """Text currently waiting for a newline or final drain."""
        return self._held.strip()

    @property
    def has_held(self) -> bool:
        """True when any non-whitespace text is waiting."""
        return bool(self._held.strip())
