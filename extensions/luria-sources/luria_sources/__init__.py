# extensions/luria-sources/luria_sources/__init__.py
"""luria-sources: does a document's identifier name the document? (#166)

A luria extension (ADR-tmplgpbp). A record turns it on by naming it:

    extensions:
      sources:
        titles:
          ARXIV: {url: "...", pattern: "..."}

and luria's lint then reports `source-mismatch`, an identifier whose
metadata names a different document, and `source-unchecked`, one nothing has
verified. `luria-sources resolve` records what upstream serves.
"""
from __future__ import annotations

from luria.extensions import Report

from .settings import parse

CLASSES = ("source-mismatch", "source-unchecked")


def lint(settings: dict) -> Report:
    """This record's findings, in the shape luria's lint reports."""
    from .check import mismatch_lines
    wrong, unchecked, stale = mismatch_lines()
    sections = []
    if wrong:
        sections.append((
            "source-mismatch",
            f"{len(wrong)} identifier(s) name a different document than the "
            "one recorded (`source-ok:` acknowledges a deliberate one, "
            "`luria-sources resolve` refreshes what upstream serves)", wrong))
    # Not the same finding, and the difference is the whole point: this one
    # says nobody has ever asked.
    if unchecked:
        sections.append((
            "source-unchecked",
            f"{len(unchecked)} identifier(s) nothing has verified — upstream "
            "could not be reached and the lockfile has no answer "
            "(`luria-sources resolve` when the network is back)", unchecked))
    required = ({"source-unchecked": '`extensions.sources.network: "require"`'}
                if parse(settings).network == "require" else {})
    return Report(sections=sections, stale=stale, required=required)
