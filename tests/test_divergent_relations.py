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
