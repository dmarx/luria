"""`undescribed-fields`: a field, relation or vocabulary value with no blurb
(ADR-184).

`undescribed-schemes` reports a family the record description cannot say
anything about. This is the same gap one level down, where mantle shows a
note beside every name and value the record describes: a missing blurb is a
hole a reader sees. A disclosure, so off until `lint.describe` names the
kinds a record wants held; acknowledged in config, where the text would go.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from luria import config, lint, undescribed

BASE = """
issue_url: https://example.test/issues/{n}
vocabularies:
  topics:
    alpha: {label: Alpha, blurb: the first one}
    beta: {label: Beta}
  moods:
    label: Moods
    blurb: How the entry reads.
    terms:
      calm: {blurb: quiet}
      loud: {}
schemes:
  LIT:
    dir: record/literature.d
    title: Reading
    references:
      cites:
        scheme: LIT
        many: true
        required: false
        blurb: The papers this one builds on.
      answers:
        scheme: LIT
        required: false
    fields:
      tags:
        vocabulary: topics
        many: true
      mood:
        vocabulary: moods
      stage:
        type: integer
        blurb: How far along the reading is.
      rank:
        type: integer
LINT
"""


def project(tmp_path: Path, monkeypatch, lint_table: str = "") -> Path:
    (tmp_path / "luria.yaml").write_text(BASE.replace("LINT", lint_table))
    d = tmp_path / "record" / "literature.d"
    d.mkdir(parents=True, exist_ok=True)
    (d / "LIT-001.md").write_text(
        "---\nstatus: Active\ntitle: N\ntags:\n- alpha\nmood: calm\n"
        "date: '2026-01-01'\n---\n\n# LIT-001: N\n\nBody.\n")
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    return tmp_path


def test_off_by_default(tmp_path, monkeypatch):
    """A disclosure (DP-010): a record that has not asked hears nothing."""
    project(tmp_path, monkeypatch)
    assert undescribed.rows() == []
    assert "undescribed-fields" not in {n for n, _, _ in lint.status_sections()}


def test_fields_names_each_plain_field_and_vocabulary(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch, "lint:\n  describe: [fields]\n")
    rows = undescribed.rows()
    assert any(r.startswith("LIT.rank:") for r in rows)
    # A vocabulary is described where it is declared, once, not per field
    # that draws on it.
    assert any(r.startswith("topics:") and "vocabularies.topics" in r
               for r in rows)
    assert not any(r.startswith(("LIT.stage:", "moods:", "LIT.cites:",
                                 "LIT.answers:", "topics.beta"))
                   for r in rows)


def test_relations_names_each_reference(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch, "lint:\n  describe: [relations]\n")
    rows = undescribed.rows()
    assert [r.split(":")[0] for r in rows] == ["LIT.answers"]
    assert "schemes.LIT.references.answers" in rows[0]


def test_values_are_reported_once_where_the_vocabulary_is_declared(
        tmp_path, monkeypatch):
    project(tmp_path, monkeypatch, "lint:\n  describe: [values]\n")
    rows = undescribed.rows()
    assert sorted(r.split(":")[0] for r in rows) == ["moods.loud",
                                                     "topics.beta"]


def test_a_sourced_value_is_described_by_its_document(tmp_path, monkeypatch):
    """A sourced term's blurb is its document's summary, or the body's
    opening paragraph; the row names the document, which is where to write."""
    (tmp_path / "luria.yaml").write_text("""
vocabularies:
  lines:
    source: LINE
schemes:
  LINE:
    dir: record/lines.d
    title: Lines
    blurb: Lines of inquiry.
lint:
  describe: [values]
""")
    d = tmp_path / "record" / "lines.d"
    d.mkdir(parents=True)
    (d / "LINE-001.md").write_text(
        "---\nstatus: Active\ntitle: One\nslug: one\nsummary: The first.\n"
        "date: '2026-01-01'\n---\n\n# LINE-001: One\n")
    (d / "LINE-002.md").write_text(
        "---\nstatus: Active\ntitle: Two\nslug: two\ndate: '2026-01-01'\n"
        "---\n\n# LINE-002: Two\n\n## Heading only\n")
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    rows = undescribed.rows()
    assert len(rows) == 1
    assert rows[0].startswith("lines.two:") and "LINE-002" in rows[0]


def test_an_acknowledgement_excuses_its_row(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch,
            "lint:\n  describe: [relations]\n"
            "  describe_ok:\n    LIT.answers: internal, never shown\n")
    assert undescribed.rows() == []
    assert undescribed.acknowledged() == 1


def test_an_acknowledgement_that_excuses_nothing_is_reported(
        tmp_path, monkeypatch):
    """One that excuses nothing is reported stale (DP-001's corollary): the
    thing gained a blurb, or never existed, or its kind is not checked."""
    project(tmp_path, monkeypatch,
            "lint:\n  describe: [relations]\n"
            "  describe_ok:\n"
            "    LIT.answers: internal\n"
            "    LIT.cites: has a blurb now\n"
            "    LIT.gone: no such field\n"
            "    LIT.rank: fields are not checked here\n")
    rows = undescribed.rows()
    stale = sorted(r.split(":")[0] for r in rows)
    assert stale == ["lint.describe_ok.LIT.cites", "lint.describe_ok.LIT.gone",
                     "lint.describe_ok.LIT.rank"]
    assert all("excuses nothing" in r for r in rows)


def test_the_class_is_a_lint_class(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch, "lint:\n  describe: [relations]\n")
    assert "undescribed-fields" in lint.failable()
    names = {n: rows for n, _, rows in lint.status_sections()}
    assert [r.split(":")[0] for r in names["undescribed-fields"]] \
        == ["LIT.answers"]


@pytest.mark.parametrize("table, says", [
    ("lint:\n  describe: [fields, colours]\n", "colours"),
    ("lint:\n  describe: fields\n", "list"),
    ("lint:\n  describe_ok:\n    LIT.rank: why\n", "describe"),
    ("lint:\n  describe: [fields]\n  describe_ok:\n    LIT.rank: ''\n",
     "reason"),
])
def test_a_misread_setting_is_refused(tmp_path, monkeypatch, table, says):
    """A kind that does not exist would check nothing; an acknowledgement
    with nothing turned on would excuse nothing, silently (DP-001)."""
    project(tmp_path, monkeypatch, table)
    with pytest.raises(ValueError, match=says):
        config.current()


def test_a_registered_relation_names_the_registry(tmp_path, monkeypatch):
    """A relation declared once under `relations:` is described there, for
    every scheme it reaches; the row says so, and that a scheme may narrow
    it with its own (`registry.py`). Found firing on nucleation, where the
    row first said to edit a scheme table the relation was never in."""
    (tmp_path / "luria.yaml").write_text("""
relations:
  answers:
    field: answers
    converse: answered_by
    derived: converse
    many: true
    required: false
    between: {LIT: Q}
schemes:
  LIT: {dir: record/literature.d, title: Reading}
  Q: {dir: record/questions.d, title: Questions}
lint:
  describe: [relations]
""")
    for d in ("literature.d", "questions.d"):
        (tmp_path / "record" / d).mkdir(parents=True)
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    rows = undescribed.rows()
    assert [r.split(":")[0] for r in rows] == ["LIT.answers", "Q.answered_by"]
    assert "`relations.answers.blurb`" in rows[0]
    assert "`relations.answers.converse_blurb`" in rows[1]
