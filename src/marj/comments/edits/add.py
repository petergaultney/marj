"""Anchor a new thread and append its first comment."""

import typing as ty

from .. import kinds, model
from . import _write
from ._edit import Added

_QUOTE_CONTEXT: ty.Final = 32  # characters kept on each side of a quote


def add_comment(
    text: str,
    kind: model.FileKind,
    start: int,
    end: int,
    *,
    author: str,
    body: str,
    at: str | None = None,
    comment_id: str | None = None,
    by_lemon: bool = False,
) -> Added:
    """Anchor a new thread on `text[start:end]` and append its first comment.

    The file's kind places the markers (see `kinds`): a range that starts or ends inside
    code grows to cover it, since a marker there would be text. In Python an anchor
    covers whole lines, and an empty range anchors the line it is on; in Markdown an
    empty range is a point anchor. When the anchor covers more than the range, the record
    keeps the range's words (`quote`).
    """
    doc = _write.writable(text, kind)
    body_end = doc.section.start if doc.section else len(text)
    if not 0 <= start <= end <= body_end:
        raise ValueError(f"range {start}-{end} is not in the file's body (0-{body_end})")
    start, end = _before_crlf(text, start), _before_crlf(text, end)

    if comment_id is not None:
        _write.check_id_free(doc, comment_id)
    comment_id = comment_id or _write.new_id(doc)
    anchor_edits = kinds.get(kind).place_anchor(text, start, end, doc, comment_id)
    record: dict[str, ty.Any] = {
        "id": comment_id,
        "author": author,
        "at": at or _write.now(),
        "body": body,
    }
    if quote := _quote(text, start, end, anchor_edits):
        record["quote"] = quote._asdict()
    if by_lemon:
        record["by"] = "lemon"
    added = Added(comment_id, [*anchor_edits, _write.append_record(text, doc, record)])
    _write.check_readable(
        doc, text, added.edits, comment_id=comment_id, new_markers=len(anchor_edits)
    )
    return added


def _quote(text: str, start: int, end: int, anchor_edits: list[model.Edit]) -> model.Quote | None:
    """The words selected, when the markers had to go around more than them, as around the whole
    of a code block."""
    if len(anchor_edits) != 2:
        return None

    selected = text[start:end]
    start += len(selected) - len(selected.lstrip())
    end = start + len(selected.strip())
    opened, closed = anchor_edits[0].start, anchor_edits[1].start
    if not opened <= start < end <= closed:
        return None

    before, after = text[opened:start], text[end:closed]
    if not before.strip() and not after.strip():
        return None

    return model.Quote(
        text[start:end], before[-_QUOTE_CONTEXT:], after[:_QUOTE_CONTEXT], start - opened
    )


def _before_crlf(text: str, position: int) -> int:
    """`position`, moved off the middle of a CRLF, where a marker would leave a bare CR."""
    between_cr_and_lf = 0 < position < len(text) and text[position - 1 : position + 1] == "\r\n"
    return position - 1 if between_cr_and_lf else position
