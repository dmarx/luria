"""The lint's warning classes, as the documentation lists them.

DOC-003 lists every class `lint.fail_on` may name, a hand-kept projection of
`lint.FAILABLE`. It had drifted by two (`derived-relations`,
`divergent-relations`) when `undescribed-fields` was added, so the property
is guarded rather than the list trusted (DP-003, rung 2).
"""
from __future__ import annotations

import re
from pathlib import Path

from luria import lint

DOC = Path(__file__).resolve().parent.parent / "record" / "docs.d" / "DOC-003.md"


def test_the_documented_classes_are_the_failable_ones():
    text = DOC.read_text(encoding="utf-8")
    start = text.index("`unresolved-codes` ·")
    listed = set(re.findall(r"`([a-z-]+)`", text[start:text.index(
        "plus the classes", start)]))
    assert listed == set(lint.FAILABLE), (
        f"missing {sorted(set(lint.FAILABLE) - listed)}, "
        f"extra {sorted(listed - set(lint.FAILABLE))}")
