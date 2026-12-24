"""The words a thread is about, which its anchor may cover more than (`model.Quote`)."""

import json
import os
import re

from . import model


def span(text: str, anchor: model.Anchor, root: model.Comment) -> tuple[int, int]:
    """Where the words *root* is about are in *text*: the copy of its quote in the anchored text
    whose surroundings are most like the quote's, then the nearest to where it was; or all of the
    anchored text when there is no quote, or no copy with anything of its surroundings."""
    quote, anchored = root.quote, text[anchor.start : anchor.end]
    if quote is None:
        return anchor.start, anchor.end

    def alike(at: int) -> int:
        before = anchored[:at][::-1]
        after = anchored[at + len(quote.exact) :]
        return len(os.path.commonprefix([before, quote.prefix[::-1]])) + len(
            os.path.commonprefix([after, quote.suffix])
        )

    copies = [m.start() for m in re.finditer(f"(?={re.escape(quote.exact)})", anchored)]
    best = max(copies, key=lambda at: (alike(at), -abs(at - quote.start)), default=None)
    if best is None or not alike(best):
        return anchor.start, anchor.end

    return anchor.start + best, anchor.start + best + len(quote.exact)


def quoted(quote: model.Quote) -> str:
    """The words on one line, in quotation marks."""
    return json.dumps(" ".join(quote.exact.split()), ensure_ascii=False)
