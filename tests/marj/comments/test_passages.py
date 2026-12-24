"""A comment on part of a stretch of code, whose anchor covers all of it, keeps the part."""

import pytest

from marj import doc_plugin
from marj.comments import edits, listing, parse, passages

_FENCE = "Run it:\n\n```python\nrewrite(x)\nwrite = open(x)\nwrite(x)\n```\n\nDone.\n"


def _commented(text: str, start: int, end: int, kind="markdown") -> str:
    return edits.apply(
        text,
        edits.add_comment(
            text, kind, start, end, author="Ada", body="why?", comment_id="k7q"
        ).edits,
    )


def _about(text: str, kind="markdown") -> tuple[int, int]:
    doc = parse.parse(text, kind)
    assert not doc.errors
    return passages.span(text, doc.anchor("k7q"), doc.comments[0])


@pytest.mark.parametrize("nth", [1, 2])
def test_a_word_in_a_code_block_is_what_the_thread_is_about(nth) -> None:
    line = ["", "write = open", "write(x)\n```"][nth]
    at = _FENCE.index(line)

    said = _commented(_FENCE, at, at + 5)

    start, end = _about(said)
    assert said[start:end] == "write"
    assert said[start:].startswith(line)
    assert f"span {start} {end}" in doc_plugin.answer("threads", "/n/a.md", said, set())


def test_the_words_are_followed_when_the_code_around_them_changes() -> None:
    at = _FENCE.index("write(x)\n```")
    said = _commented(_FENCE, at, at + 5).replace("rewrite(x)\n", "import os\n\nrewrite(x)\n")

    start, _ = _about(said)

    assert said[start:].startswith("write(x)\n```")


def test_a_thread_whose_words_are_gone_is_about_all_of_its_anchor() -> None:
    at = _FENCE.index("open")
    said = _commented(_FENCE, at, at + 4).replace("open(x)", "None")

    start, end = _about(said)

    assert said[start:end].startswith("```python\n")
    assert said[start:end].rstrip().endswith("```")


@pytest.mark.parametrize(
    ("text", "selected", "kind"),
    [
        ("Run `ship it` now.\n", "ship", "markdown"),
        ("Run `ship it` now.\n", "Run `ship", "markdown"),
        ("x = [1, 2]\n", "[1", "python"),
        ('<p title="a b">x</p>\n', "a b", "html"),
    ],
)
def test_part_of_what_an_anchor_must_cover_is_kept(text, selected, kind) -> None:
    at = text.index(selected)

    said = _commented(text, at, at + len(selected), kind)

    start, end = _about(said, kind)
    assert said[start:end] == selected


@pytest.mark.parametrize(
    "quote",
    ['"write"', '{"exact": "write"}', '{"exact": "", "prefix": "", "suffix": "", "start": 0}'],
)
def test_a_quote_that_isnt_one_is_an_error(quote) -> None:
    record = f'{{"id": "k7q", "author": "Ada", "at": "2026-12-24T20:00:00Z", "body": "x", "quote": {quote}}}'

    doc = parse.parse(f"a\n\n<!-- [marj:threads]\n{record}\n-->\n", "markdown")

    assert ["`quote`" in e.message for e in doc.errors] == [True]


def test_a_selection_the_markers_fit_keeps_no_quote() -> None:
    assert '"quote"' not in _commented("Ship it on Friday.\n", 5, 7)
    assert '"quote"' not in _commented("- Ship it\n", 0, 9)


def test_a_reader_of_the_thread_is_told_the_words() -> None:
    at = _FENCE.index("write(x)\n```")
    said = _commented(_FENCE, at, at + 5)

    assert 'about "write"' in listing.render(said, parse.parse(said, "markdown"))
    assert 'Ada [k7q, new thread, about "write"]:' in doc_plugin.answer(
        "threads", "/n/a.md", said, set()
    )


def test_moving_the_anchor_forgets_the_words() -> None:
    at = _FENCE.index("open")
    said = _commented(_FENCE, at, at + 4)
    to = said.index("Done")

    moved = edits.apply(said, edits.reanchor(said, "markdown", "k7q", to, to + 4))

    start, end = _about(moved)
    assert moved[start:end] == "Done"
    assert '"quote"' not in moved
