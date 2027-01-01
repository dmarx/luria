# tests/test_split_codes.py
"""A code a line wrap split at its hyphen is rejoined by `luria repair`.

A wrapper that breaks at hyphens (Python's `textwrap` does by default) turns
`CLAIM-1081` into `CLAIM-` at the end of one line and `1081` at the start of
the next. No scan reads the result as a code: it is never linked, never
checked, never renumbered by concretization, and a reader sees a broken one.
Nucleation found 81 of them in one pass, from at least two tools.

The lint reports each (`split-codes`), and the repair rejoins it, before the
link fixer runs, so the code is linked in the same pass. It is joined only
when the rejoined code names a document or a former spelling of one. A
fenced block, a code span and a `formerly:` list are left alone.

`CODE- tail` on one line is the same defect in frontmatter, where a YAML
dumper writing back a wrapped folded scalar turns the line break into a
space, and is rejoined there. In the body no tool writes it, and where a
record has it, it is a quotation of the defect, so it is left.
"""
from __future__ import annotations

from pathlib import Path

from _scheme import decision

from luria import doc_refs, repair


def page(project: Path, body: str, name: str = "CONTRIBUTING.md") -> Path:
    path = project / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body)
    return path


def test_a_code_split_across_lines_is_reported(project):
    decision(project, 1, "Active")
    page(project, "It rests on ADR-\n001 and nothing else.\n")
    rows = doc_refs.split_codes()
    assert len(rows) == 1 and "ADR-001" in rows[0] and "CONTRIBUTING.md:1" in rows[0]


def test_the_repair_rejoins_it_and_links_it(project):
    decision(project, 1, "Active")
    path = page(project, "It rests on ADR-\n001 and nothing else.\n")
    repair.apply()
    text = path.read_text()
    assert "ADR-\n" not in text
    assert "ADR-001" in text and "nothing else" in text
    assert doc_refs.split_codes() == []


def test_an_indented_continuation_is_rejoined(project):
    """A folded YAML scalar indents its continuation lines."""
    decision(project, 1, "Active")
    path = page(project, "---\nsummary: >-\n  It rests on ADR-\n  001, and\n"
                         "  so on.\n---\n\nBody.\n", name="CONTRIBUTING.md")
    assert doc_refs.rejoin_split_codes() == [path]
    assert "It rests on ADR-001, and\n" in path.read_text()


def test_a_former_spelling_is_rejoined(project):
    """A temporary code promotion missed because the wrap hid it."""
    doc = decision(project, 1, "Active")
    doc.write_text(doc.read_text().replace(
        "status: Active\n", "status: Active\nformerly:\n- ADR-tmpab123\n"))
    path = page(project, "See ADR-\ntmpab123 here.\n")
    assert doc_refs.rejoin_split_codes() == [path]
    assert "See ADR-tmpab123 here." in path.read_text()


def test_a_code_naming_nothing_is_left(project):
    decision(project, 1, "Active")
    path = page(project, "A count: ADR-\n999 of them.\n")
    assert doc_refs.split_codes() == []
    assert doc_refs.rejoin_split_codes() == []
    assert path.read_text() == "A count: ADR-\n999 of them.\n"


def test_one_line_form_in_frontmatter_is_rejoined(project):
    """A YAML dumper folds a wrapped scalar's line break into a space."""
    decision(project, 1, "Active")
    path = page(project, "---\nsummary: It rests on ADR- 001 alone.\n---\n\n"
                         "Quoted: ADR- 001.\n", name="CONTRIBUTING.md")
    rows = doc_refs.split_codes()
    assert rows == ["CONTRIBUTING.md:2 ADR- 001 → ADR-001"]
    doc_refs.rejoin_split_codes()
    assert path.read_text() == ("---\nsummary: It rests on ADR-001 alone.\n"
                                "---\n\nQuoted: ADR- 001.\n")


def test_one_line_form_in_the_body_is_a_quotation_and_left(project):
    decision(project, 1, "Active")
    body = 'The wrap split codes ("ADR- 001") before.\n'
    path = page(project, body)
    assert doc_refs.split_codes() == []
    assert doc_refs.rejoin_split_codes() == []
    assert path.read_text() == body


def test_fenced_blocks_and_code_spans_are_left(project):
    decision(project, 1, "Active")
    body = "```\nADR-\n001\n```\n\nAnd `ADR-\n001` too.\n"
    path = page(project, body)
    assert doc_refs.rejoin_split_codes() == []
    assert path.read_text() == body


def test_the_repair_is_idempotent(project):
    decision(project, 1, "Active")
    page(project, "It rests on ADR-\n001 and nothing else.\n")
    repair.apply()
    assert doc_refs.rejoin_split_codes() == []


def test_lint_reports_the_class_until_repaired(project):
    from luria import lint
    decision(project, 1, "Active")
    page(project, "It rests on ADR-\n001 and nothing else.\n")
    assert any(cls == "split-codes" for cls, _, _ in lint.status_sections())
    repair.apply()
    assert not any(cls == "split-codes" for cls, _, _ in lint.status_sections())
