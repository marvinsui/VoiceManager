"""Tests for newline-delimited streamed TTS chunking."""
from voicemanager.pipeline.clause_chunker import ClauseChunker


def test_no_piece_before_newline():
    c = ClauseChunker()
    c.feed("first sentence. second sentence")
    assert c.poll() == []
    assert c.held_text == "first sentence. second sentence"


def test_newline_ends_piece_and_is_preserved():
    c = ClauseChunker()
    c.feed("first sentence.\nsecond sentence")
    assert c.poll() == ["first sentence.\n"]
    assert c.held_text == "second sentence"


def test_multiple_newlines_dispatch_multiple_pieces():
    c = ClauseChunker()
    c.feed("one\ntwo\nthree")
    assert c.poll() == ["one\n", "two\n"]
    assert c.held_text == "three"


def test_crlf_is_preserved_as_one_newline_terminated_piece():
    c = ClauseChunker()
    c.feed("one\r\ntwo")
    assert c.poll() == ["one\r\n"]
    assert c.held_text == "two"


def test_newline_can_arrive_in_a_later_frame():
    c = ClauseChunker()
    c.feed("unfinished piece")
    assert c.poll() == []
    c.feed("\nnext")
    assert c.poll() == ["unfinished piece\n"]
    assert c.held_text == "next"


def test_punctuation_and_playback_do_not_trigger_a_cut():
    c = ClauseChunker(first_piece_words=1, first_piece_deadline_ms=1,
                      later_piece_words=1, unplayed_margin_ms=1,
                      mark_min_words=1, word_grace_ms=0)
    c.feed("one, two. three!")
    c.record_audio(5.0, now=0.0)
    assert c.poll(now=100.0) == []
    assert c.held_text == "one, two. three!"


def test_drain_returns_unterminated_tail():
    c = ClauseChunker()
    c.feed("tail without newline")
    assert c.drain() == ["tail without newline"]
    assert c.held_text == ""


def test_drain_after_newline_returns_only_tail():
    c = ClauseChunker()
    c.feed("complete\ntail")
    assert c.poll() == ["complete\n"]
    assert c.drain() == ["tail"]


def test_empty_and_blank_input():
    c = ClauseChunker()
    c.feed("")
    assert c.poll() == []
    assert c.drain() == []


def test_whitespace_only_piece_is_still_cut_on_newline():
    c = ClauseChunker()
    c.feed("   \ntext")
    assert c.poll() == ["   \n"]
    assert c.held_text == "text"


def test_next_deadline_is_none():
    c = ClauseChunker()
    c.feed("waiting")
    assert c.next_deadline() is None


def test_unplayed_estimate_is_zero():
    c = ClauseChunker()
    c.record_audio(3.0)
    assert c.unplayed_estimate() == 0.0
