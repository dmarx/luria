#!/usr/bin/env python3
"""Editing one code in a list-valued frontmatter field, among comments.

A record explains its relations in comments inside the list. Reading the list
only up to the first comment dropped the field's header and orphaned the
entries after it: a parse error, or, under another list, a silent merge."""

from __future__ import annotations

from luria.adr_index import parse_frontmatter
from luria.field_edit import drop_from_field

DOC = """---
extends:
- LIT-1
compared_against:
- LIT-2
# why LIT-3 is here
# and not LIT-9
- LIT-3
- LIT-4  # a note
title: T
---

body
"""


def fields(text: str) -> dict:
    return parse_frontmatter(text)[0]


def test_dropping_the_entries_above_a_comment_keeps_the_field():
    out = drop_from_field(DOC, "compared_against", "LIT-2")
    assert fields(out)["compared_against"] == ["LIT-3", "LIT-4"]
    assert fields(out)["extends"] == ["LIT-1"]  # nothing merged into it
    assert "# why LIT-3 is here\n# and not LIT-9\n- LIT-3\n" in out


def test_an_entry_below_a_comment_is_dropped():
    out = drop_from_field(DOC, "compared_against", "LIT-3")
    assert fields(out)["compared_against"] == ["LIT-2", "LIT-4"]
    assert "# why LIT-3 is here" in out  # prose is a person's to delete


def test_an_entry_with_a_trailing_comment_is_dropped_and_kept_whole():
    assert fields(drop_from_field(DOC, "compared_against", "LIT-4"))[
        "compared_against"] == ["LIT-2", "LIT-3"]
    assert "- LIT-4  # a note\n" in drop_from_field(
        DOC, "compared_against", "LIT-2")


def test_dropping_the_last_entry_drops_the_field():
    out = DOC
    for code in ("LIT-2", "LIT-3", "LIT-4"):
        out = drop_from_field(out, "compared_against", code)
    assert "compared_against" not in fields(out)
    assert fields(out)["extends"] == ["LIT-1"]


def test_a_comment_after_the_list_belongs_to_the_next_field():
    text = DOC.replace("title: T", "# about the title\ntitle: T")
    out = drop_from_field(text, "compared_against", "LIT-2")
    assert "- LIT-4  # a note\n# about the title\ntitle: T\n" in out


def test_a_scalar_is_dropped_with_its_field():
    text = "---\nextends: LIT-1  # why\ntitle: T\n---\n"
    assert "extends" not in fields(drop_from_field(text, "extends", "LIT-1"))
    assert drop_from_field(text, "extends", "LIT-2") == text
