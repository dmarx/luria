# tests/test_stated_once.py
"""An edge is stated once; its reverse is presented, never stored (ADR-174).

A relation's converse is a reading of the same edge. Every reader gets it by
querying (`held/4`, the export's `target`), so luria does not write it into
the other document. A one-sided pair is the intended shape, not a finding,
and an edge stored on both documents is one copy too many: `luria repair`
keeps the copy in the document whose code sorts first. A relation whose
readers open raw files can opt into completion with `complete: true`, and
then completion and its finding work as before.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from _config import merged

from luria import config, link_refs, lint, relations, repair


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


STATED = """
schemes:
  LIT:
    references:
      extends:
        scheme: LIT
        required: false
        many: true
        converse: extended_by
      extended_by:
        scheme: LIT
        required: false
        many: true
        converse: extends
      compared_against:
        scheme: LIT
        required: false
        many: true
        converse: compared_against
"""

COMPLETE = """
schemes:
  LIT:
    references:
      compared_against:
        scheme: LIT
        required: false
        many: true
        converse: compared_against
        complete: true
"""


def project(tmp_path, monkeypatch, extra: str = STATED) -> Path:
    write(tmp_path, "luria.yaml", merged("""
                                  issue_url: https://example.test/issues/{n}
                                  schemes:
                                    LIT:
                                      dir: record/literature.d
                                      output: docs/literature
                                  """, extra))
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    return tmp_path


def note(root: Path, number: int, **fields) -> Path:
    front = ["---", "status: Active", "title: 'A note'", "tags:", "- record",
             "date: '2026-01-01'", f"number: {number}"]
    for name, codes in fields.items():
        front.append(f"{name}:")
        front += [f"- {c}" for c in codes]
    front += ["---", "", f"# LIT-{number:03d}: A note", "", "Body."]
    return write(root, f"record/literature.d/LIT-{number:03d}.md",
                 "\n".join(front) + "\n")


def held(path: Path, field: str) -> list[str]:
    from luria.adr_index import parse_frontmatter
    value = parse_frontmatter(path.read_text())[0].get(field)
    return [] if value is None else [str(v) for v in
                                     (value if isinstance(value, list)
                                      else [value])]


def sections() -> set[str]:
    return {n for n, _, _ in lint.status_sections()}


# --- stated once is the default ---------------------------------------------

def test_a_symmetric_edge_stated_once_is_not_completed(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    note(root, 1, compared_against=["LIT-002"])
    two = note(root, 2)
    before = two.read_text()
    link_refs.run(fix=True)
    assert two.read_text() == before
    assert relations.rows() == []
    assert "one-sided-relations" not in sections()


def test_an_undirected_pair_stated_once_is_not_completed(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    note(root, 2, extends=["LIT-001"])
    one = note(root, 1)
    before = one.read_text()
    link_refs.run(fix=True)
    assert one.read_text() == before
    assert relations.rows() == []


def test_the_reverse_is_still_read(tmp_path, monkeypatch):
    """Not stored is not lost: `held/4` reads the edge from either side."""
    root = project(tmp_path, monkeypatch)
    note(root, 1, compared_against=["LIT-002"])
    note(root, 2, extends=["LIT-001"])
    note(root, 3)
    assert relations.edges("LIT", "compared_against")["LIT-002"] == {"LIT-001"}
    assert relations.edges("LIT", "extended_by")["LIT-001"] == {"LIT-002"}


def test_undirected_relations_is_no_longer_a_class(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    assert "undirected-relations" not in lint.FAILABLE
    assert not hasattr(relations, "undirected_rows")


# --- a second copy is dropped -----------------------------------------------

def test_a_symmetric_edge_stored_twice_keeps_the_lower_code(
        tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    one = note(root, 1, compared_against=["LIT-002"])
    two = note(root, 2, compared_against=["LIT-001"])
    assert "duplicate-relations" in sections()
    row, = relations.duplicate_rows()
    assert "LIT-002" in row and "luria repair" in row
    repair.apply()
    assert held(one, "compared_against") == ["LIT-002"]
    assert held(two, "compared_against") == []
    assert relations.duplicate_rows() == []


def test_an_undirected_edge_stored_twice_keeps_the_lower_code(
        tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    one = note(root, 1, extended_by=["LIT-002"])
    two = note(root, 2, extends=["LIT-001"])
    repair.apply()
    assert held(one, "extended_by") == ["LIT-002"]
    assert held(two, "extends") == []
    # The edge is still there, read from the side that holds it.
    assert relations.edges("LIT", "extends")["LIT-002"] == {"LIT-001"}


def test_dropping_a_duplicate_keeps_the_fields_other_codes(
        tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    note(root, 1, compared_against=["LIT-003"])
    note(root, 2)
    three = note(root, 3, compared_against=["LIT-001", "LIT-002"])
    repair.apply()
    assert held(three, "compared_against") == ["LIT-002"]


def test_dropping_duplicates_is_idempotent(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    note(root, 1, compared_against=["LIT-002"])
    note(root, 2, compared_against=["LIT-001"])
    assert repair.apply()
    assert repair.apply() == []


def test_duplicate_relations_is_a_class(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    assert "duplicate-relations" in lint.FAILABLE


# --- completion is opted into -----------------------------------------------

def test_a_complete_relation_is_completed_and_reported(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, COMPLETE)
    note(root, 1, compared_against=["LIT-002"])
    two = note(root, 2)
    assert relations.rows()
    assert "one-sided-relations" in sections()
    link_refs.run(fix=True)
    assert held(two, "compared_against") == ["LIT-001"]


def test_a_complete_relation_keeps_both_copies(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, COMPLETE)
    one = note(root, 1, compared_against=["LIT-002"])
    two = note(root, 2, compared_against=["LIT-001"])
    assert relations.duplicate_rows() == []
    repair.apply()
    assert held(one, "compared_against") == ["LIT-002"]
    assert held(two, "compared_against") == ["LIT-001"]


def test_complete_on_a_derived_side_is_refused(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch, """
schemes:
  LIT:
    references:
      extends:
        scheme: LIT
        required: false
        many: true
        converse: extended_by
        complete: true
      extended_by:
        scheme: LIT
        required: false
        many: true
        converse: extends
        derived: true
""")
    with pytest.raises(ValueError, match="complete"):
        config.current()


def test_complete_must_be_a_boolean(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch, COMPLETE.replace("complete: true",
                                                    "complete: 'yes'"))
    with pytest.raises(ValueError, match="complete"):
        config.current()


def test_a_registered_relation_may_be_complete(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch, """
relations:
  comparison:
    field: compared_against
    converse: compared_against
    many: true
    required: false
    complete: true
    between:
      LIT: LIT
""")
    ref, = [r for r in config.current().schemes["LIT"].references
            if r.field == "compared_against"]
    assert ref.complete


def test_a_registered_relation_refuses_complete_with_derived(
        tmp_path, monkeypatch):
    project(tmp_path, monkeypatch, """
relations:
  extension:
    field: extends
    converse: extended_by
    derived: converse
    many: true
    required: false
    complete: true
    between:
      LIT: LIT
""")
    with pytest.raises(ValueError, match="complete"):
        config.current()
