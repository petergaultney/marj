"""What giving comments new ids and moving anchors share: rewriting a record's line and a marker
in place."""

import json
import re
import typing as ty
from collections import abc

from .. import kinds, model, records


def record_edit(
    text: str,
    kind: model.FileKind,
    line: records.RecordLine,
    fields: dict[str, ty.Any],
    without: abc.Collection[str] = (),
) -> model.Edit:
    """The record on `line` with `fields` set and those named in `without` gone, written over the line from its start to the
    end of its JSON; the line's ending, and a Markdown section's `-->` after it, stay."""
    kept = {k: v for k, v in json.loads(line.json_text).items() if k not in without}
    record = kept | fields
    end = text.index(line.json_text, line.offset) + len(line.json_text)
    return model.Edit(
        line.offset, end, kinds.get(kind).encode_record(records.json_line(record), "")
    )


def marker_edit(kind: model.FileKind, match: re.Match[str], comment_id: str) -> model.Edit:
    return model.Edit(match.start(), match.end(), kinds.get(kind).spell_marker(match, comment_id))
