# tests/test_materialize.py
"""A pattern that `writes:` a field: membership the record derives, stored
on the documents it derives it for.

A super-line over threads is the case: a claim tagged with one of the
line's thread topics belongs to the line, and a record that wants every
reader — lint, views, chains, other tools — to see that stores it on the
claim. Stored by hand, every new claim has to remember. Declared once as a
pattern that writes `line:`, the lint names what is missing and
`luria link --fix` writes it, as it writes a converse.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from luria import config, link_refs, materialize

CONFIG = """\
issue_url: https://example.test/issues/{n}
vocabularies:
  statuses:
    Active: {}
  topics:
    source: TOPIC
  lines:
    source: LINE
schemes:
  TOPIC:
    dir: record/topics.d
    output: docs/topics
    active: Active
    render: index
    fields:
      status: {vocabulary: statuses}
      slug: {unique: true}
  LINE:
    dir: record/lines.d
    output: docs/lines
    active: Active
    render: index
    fields:
      status: {vocabulary: statuses}
      slug: {unique: true}
    references:
      threads: {scheme: TOPIC, many: true, required: false}
  CLAIM:
    dir: record/claims.d
    output: docs/claims
    active: Active
    render: index
    fields:
      status: {vocabulary: statuses}
      tags: {vocabulary: topics, many: true}
      line: {vocabulary: lines, many: true}
      title_only: {many: true}
    references:
      about: {scheme: LINE, many: true, required: false}
patterns:
  thread_line:
    match: '(c:CLAIM)-[:tags]->(t:TOPIC)<-[:threads]-(l:LINE)'
    writes: %s
"""


def _doc(path: Path, front: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\nstatus: Active\nversion: 1\n{front}"
                    f"date: '2026-01-01'\n---\n\n# {path.stem}\n\nBody.\n")


def project(tmp_path, monkeypatch, writes: str = "line") -> Path:
    (tmp_path / "luria.yaml").write_text(CONFIG % writes)
    topics, lines = tmp_path / "record/topics.d", tmp_path / "record/lines.d"
    _doc(topics / "TOPIC-001.md", "title: Sycophancy\nslug: sycophancy\n")
    _doc(topics / "TOPIC-002.md", "title: Ecology\nslug: ecology\n")
    _doc(lines / "LINE-001.md", "title: Gamed evaluators\n"
         "slug: gamed-evaluators\nthreads: [TOPIC-001]\n")
    _doc(lines / "LINE-002.md", "title: Alignment\nslug: alignment\n")
    claims = tmp_path / "record/claims.d"
    _doc(claims / "CLAIM-001.md", "title: One\ntags: [sycophancy]\n"
         "line:\n- alignment\n")
    _doc(claims / "CLAIM-002.md", "title: Two\ntags: [ecology]\n"
         "line: [alignment]\n")
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    return tmp_path


def _front(path: Path) -> dict:
    return yaml.safe_load(path.read_text().split("---\n")[1])


def test_the_lint_names_a_membership_not_yet_stored(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    rows = materialize.rows()
    assert len(rows) == 1
    assert "record/claims.d/CLAIM-001.md" in rows[0]
    assert "`line: gamed-evaluators`" in rows[0]
    assert "thread_line" in rows[0]


def test_the_fixer_appends_it_after_what_is_held(tmp_path, monkeypatch):
    """Appended, so a derived membership never displaces the primary one."""
    root = project(tmp_path, monkeypatch)
    written = materialize.complete(fix=True)
    assert [(w.path.name, w.value) for w in written] == [
        ("CLAIM-001.md", "gamed-evaluators")]
    claims = root / "record/claims.d"
    assert _front(claims / "CLAIM-001.md")["line"] == [
        "alignment", "gamed-evaluators"]
    assert _front(claims / "CLAIM-002.md")["line"] == ["alignment"]
    assert "Body." in (claims / "CLAIM-001.md").read_text()
    config.reset()
    assert materialize.rows() == []


def test_without_fix_nothing_is_written(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    before = (root / "record/claims.d/CLAIM-001.md").read_text()
    assert len(materialize.complete(fix=False)) == 1
    assert (root / "record/claims.d/CLAIM-001.md").read_text() == before


def test_link_fix_writes_it_with_the_converses(tmp_path, monkeypatch, capsys):
    root = project(tmp_path, monkeypatch)
    link_refs.run(fix=True)
    assert "gamed-evaluators" in _front(
        root / "record/claims.d/CLAIM-001.md")["line"]
    assert "1 pattern-derived value(s)" in capsys.readouterr().out


def test_a_reference_field_takes_the_code(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, writes="about")
    materialize.complete(fix=True)
    assert _front(root / "record/claims.d/CLAIM-001.md")["about"] == [
        "LINE-001"]


def test_a_value_held_under_another_spelling_is_held(tmp_path, monkeypatch):
    """An alias and its code are one node; holding either is holding it."""
    root = project(tmp_path, monkeypatch, writes="about")
    claim = root / "record/claims.d/CLAIM-001.md"
    claim.write_text(claim.read_text().replace(
        "line:\n", "about: [LINE-001]\nline:\n"))
    config.reset()
    assert materialize.rows() == []


def test_a_membership_no_longer_derived_is_left(tmp_path, monkeypatch):
    """Only additions are derived. A stored value the pattern no longer
    yields may have been asserted by a person too, and the record cannot
    tell which, so it stays."""
    root = project(tmp_path, monkeypatch)
    materialize.complete(fix=True)
    line = root / "record/lines.d/LINE-001.md"
    line.write_text(line.read_text().replace("threads: [TOPIC-001]\n", ""))
    config.reset()
    assert materialize.complete(fix=True) == []
    assert "gamed-evaluators" in _front(
        root / "record/claims.d/CLAIM-001.md")["line"]


@pytest.mark.parametrize("writes, match", [
    ("nope", "CLAIM declares no field `nope`"),
    ("tags", "TOPIC"),
    ("title_only", "title_only"),
])
def test_a_field_the_match_cannot_fill_is_refused(tmp_path, monkeypatch,
                                                  writes, match):
    """At load, in the words of the key to change: a pattern writing a field
    its last node cannot be a value of would write nonsense, or nothing."""
    project(tmp_path, monkeypatch, writes=writes)
    with pytest.raises(ValueError, match=match):
        config.current()
