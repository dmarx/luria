# tests/test_divergent_relations.py
"""`divergent-relations`: one reference field, declared on several schemes,
that names a different converse, direction, explanation or invariant on
some of them. Opt-in (`lint.divergent_relations`), since a project may mean
the difference; a mapping of field to reason acknowledges one."""
from __future__ import annotations

from pathlib import Path

import pytest

from _config import merged

from luria import config, lint, relations


def project(tmp_path: Path, monkeypatch, lint_block: str = "") -> Path:
    (tmp_path / "luria.yaml").write_text(merged("""
        issue_url: https://example.test/issues/{n}
        schemes:
          LIT:
            dir: record/literature.d
            references:
              superseded_by:
                scheme: LIT
                required: false
                many: true
          NOTE:
            dir: record/notes.d
            references:
              superseded_by:
                scheme: NOTE
                required: false
                many: true
                converse: supersedes
              supersedes:
                scheme: NOTE
                required: false
                many: true
                converse: superseded_by
                derived: true
          CASE:
            dir: record/cases.d
            references:
              superseded_by:
                scheme: CASE
                required: false
                many: false
        """, lint_block))
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    return tmp_path


def names() -> set[str]:
    return {n for n, _, _ in lint.status_sections()}


def test_off_by_default(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    assert relations.divergent_rows() == []
    assert "divergent-relations" not in names()


def test_on_reports_one_row_per_field(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch, "lint:\n  divergent_relations: true\n")
    row, = relations.divergent_rows()
    assert "superseded_by" in row
    assert "converse supersedes" in row and "NOTE" in row
    assert "no converse" in row and "CASE, LIT" in row
    assert "divergent-relations" in names()


def test_differences_of_target_or_cardinality_are_not_divergence(
        tmp_path, monkeypatch):
    # CASE's superseded_by is many: false and every target differs; neither
    # is what the relation means, so only the converse split is reported.
    project(tmp_path, monkeypatch, "lint:\n  divergent_relations: true\n")
    row, = relations.divergent_rows()
    assert "many" not in row


def test_an_acknowledged_field_is_not_reported(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch, """
        lint:
          divergent_relations:
            superseded_by: NOTE alone completes its supersessions
        """)
    assert relations.divergent_rows() == []


def test_an_acknowledgement_that_matches_nothing_is_reported(
        tmp_path, monkeypatch):
    project(tmp_path, monkeypatch, """
        lint:
          divergent_relations:
            superseded_by: NOTE alone completes its supersessions
            extends: no such divergence
        """)
    row, = relations.divergent_rows()
    assert "extends" in row and "acknowledges" in row


def test_an_acknowledgement_needs_a_reason(tmp_path, monkeypatch):
    with pytest.raises(ValueError):
        project(tmp_path, monkeypatch, """
            lint:
              divergent_relations:
                superseded_by: ""
            """)
        config.current()


def test_the_class_is_failable(tmp_path, monkeypatch):
    assert "divergent-relations" in lint.FAILABLE


# A scoped acknowledgement names the converses it accepts (#423): the
# readings the project means, and nothing a later copy might add.

SCOPED = """
    lint:
      divergent_relations:
        superseded_by:
          converses: [supersedes, null]
          why: NOTE alone completes its supersessions
    """


def test_a_scoped_acknowledgement_covers_the_converses_it_names(
        tmp_path, monkeypatch):
    project(tmp_path, monkeypatch, SCOPED)
    assert relations.divergent_rows() == []


def test_a_converse_outside_the_acknowledgement_is_reported(
        tmp_path, monkeypatch):
    project(tmp_path, monkeypatch, """
        lint:
          divergent_relations:
            superseded_by:
              converses: [supersedes]
              why: only NOTE's converse is meant
        """)
    row, = relations.divergent_rows()
    assert "superseded_by" in row and "no converse" in row
    assert "acknowledged" in row


def test_a_direction_split_within_an_accepted_converse_is_reported(
        tmp_path, monkeypatch):
    project(tmp_path, monkeypatch, """
        schemes:
          CASE:
            references:
              superseded_by:
                scheme: CASE
                required: false
                many: true
                converse: supersedes
                derived: true
              supersedes:
                scheme: CASE
                required: false
                many: true
                converse: superseded_by
        lint:
          divergent_relations:
            superseded_by:
              converses: [supersedes, null]
              why: NOTE alone completes its supersessions
        """)
    rows = [r for r in relations.divergent_rows() if "`superseded_by`" in r]
    row, = rows
    assert "derived" in row


def test_an_accepted_converse_no_longer_declared_is_reported(
        tmp_path, monkeypatch):
    project(tmp_path, monkeypatch, """
        lint:
          divergent_relations:
            superseded_by:
              converses: [supersedes, null, replaces]
              why: NOTE alone completes its supersessions
        """)
    row, = relations.divergent_rows()
    assert "replaces" in row and "no longer" in row


def test_a_scoped_acknowledgement_needs_a_why(tmp_path, monkeypatch):
    with pytest.raises(ValueError):
        project(tmp_path, monkeypatch, """
            lint:
              divergent_relations:
                superseded_by:
                  converses: [supersedes, null]
            """)
        config.current()
