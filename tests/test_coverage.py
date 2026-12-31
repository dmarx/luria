"""Coverage rules: every value of a vocabulary is named by some document
(ADR-183).

    coverage:
      line_without_summary:
        values: lines
        where: {status: [Active]}
        named_by: {scheme: EXEC, field: line, status: [Current]}

A value exists, and no document of some scheme names it: an Active line
with no current executive summary. Each rule is a warning class, lowered to
one stratified clingo rule over the facts the logic core already extracts.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from luria import config, coverage, lint

CONFIG = """\
issue_url: https://example.test/issues/{n}
vocabularies:
  statuses:
    Active: {}
    Deferred: {}
  exec-statuses:
    Current: {}
    Superseded: {}
  topics:
    alpha: {}
    beta: {}
  lines:
    source: LINE
schemes:
  LINE:
    dir: record/lines.d
    title: Lines
    fields:
      status: {vocabulary: statuses}
      slug: {unique: true}
  EXEC:
    dir: record/summaries.d
    title: Summaries
    fields:
      status:
        vocabulary: exec-statuses
        groups:
          citable: {tags: [Current]}
      line: {vocabulary: lines}
      tags: {vocabulary: topics, many: true, required: false}
%s"""

RULE = """\
coverage:
  line_without_summary:
    values: lines
    where: {status: [Active]}
    named_by:
      scheme: EXEC
      field: line
      status: [Current]
    blurb: An Active line with no current executive summary.
"""


def _doc(path: Path, code: str, front: str, body: str = "Body.") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\n{front}date: '2026-01-01'\n---\n\n# {code}\n\n"
                    f"{body}\n", encoding="utf-8")


def project(tmp_path, monkeypatch, extra: str = RULE) -> Path:
    (tmp_path / "luria.yaml").write_text(CONFIG % extra)
    lines = tmp_path / "record/lines.d"
    for n, (slug, status) in enumerate([("one", "Active"), ("two", "Active"),
                                        ("three", "Deferred"),
                                        ("four", "Active")], 1):
        _doc(lines / f"LINE-00{n}.md", f"LINE-00{n}",
             f"status: {status}\ntitle: {slug}\nslug: {slug}\n")
    summaries = tmp_path / "record/summaries.d"
    _doc(summaries / "EXEC-001.md", "EXEC-001",
         "status: Current\ntitle: S1\nline: one\ntags: [alpha]\n")
    # A superseded summary does not cover its line.
    _doc(summaries / "EXEC-002.md", "EXEC-002",
         "status: Superseded\ntitle: S2\nline: two\n")
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    return tmp_path


def test_a_value_no_document_names_is_reported(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    found = coverage.findings()
    # `three` is Deferred, outside `where`; `one` has a Current summary.
    assert found.rows == {"line_without_summary": [
        "record/lines.d/LINE-002.md: LINE-002 (two)",
        "record/lines.d/LINE-004.md: LINE-004 (four)"]}


def test_each_rule_is_a_warning_class(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    assert "line_without_summary" in lint.failable()
    assert "line_without_summary" in lint.mutable()
    sections = {n: (h, rows) for n, h, rows in lint.status_sections()}
    headline, rows = sections["line_without_summary"]
    assert "An Active line with no current executive summary" in headline
    assert "coverage-ok: line_without_summary" in headline
    assert len(rows) == 2


def test_a_status_group_is_accepted(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch, RULE.replace("status: [Current]",
                                                "status: [citable]"))
    assert len(coverage.findings().rows["line_without_summary"]) == 2


def test_without_where_or_status_every_value_and_document_counts(
        tmp_path, monkeypatch):
    project(tmp_path, monkeypatch, """\
coverage:
  any_summary:
    values: lines
    named_by: {scheme: EXEC, field: line}
""")
    assert [r.split(": ")[1] for r in
            coverage.findings().rows["any_summary"]] == [
        "LINE-003 (three)", "LINE-004 (four)"]


def test_a_declared_vocabulary_has_no_document_to_report_at(
        tmp_path, monkeypatch):
    """Its row names the value where it is declared, and only `mute` and
    `baseline` acknowledge it: there is no document to write in."""
    project(tmp_path, monkeypatch, """\
coverage:
  untagged_topic:
    values: topics
    named_by: {scheme: EXEC, field: tags}
""")
    assert coverage.findings().rows == {
        "untagged_topic": ["luria.yaml: vocabularies.topics.beta"]}


def test_an_acknowledgement_in_the_values_document(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    path = root / "record/lines.d/LINE-004.md"
    path.write_text(path.read_text().replace(
        "Body.", "Body.\n\n<!-- coverage-ok: line_without_summary — new; "
                 "summarised next month -->"))
    config.reset()
    found = coverage.findings()
    assert found.rows["line_without_summary"] == [
        "record/lines.d/LINE-002.md: LINE-002 (two)"]
    assert found.acknowledged == 1 and found.stale == []


def test_an_acknowledgement_that_answers_for_nothing_is_stale(
        tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    path = root / "record/lines.d/LINE-001.md"
    path.write_text(path.read_text().replace(
        "Body.", "Body.\n\n<!-- coverage-ok: line_without_summary — x -->\n"
                 "<!-- coverage-ok: no_such_rule — y -->"))
    config.reset()
    stale = coverage.findings().stale
    assert len(stale) == 2
    assert any("answers for no value" in s for s in stale)
    assert any("no_such_rule" in s and "no coverage rule" in s for s in stale)
    assert any("coverage" in s for s in
               dict((n, rows) for n, _, rows in lint.status_sections())
               ["stale-directives"])


def test_a_code_in_the_acknowledgement_is_not_a_citation(
        tmp_path, monkeypatch):
    """The directive's reason is the directive's, not a citation (DP-013)."""
    from luria import ref_status
    root = project(tmp_path, monkeypatch)
    path = root / "record/lines.d/LINE-004.md"
    path.write_text(path.read_text().replace(
        "Body.", "Body.\n\n<!-- coverage-ok: line_without_summary — "
                 "EXEC-001 covers it in passing -->"))
    config.reset()
    cited = ref_status.scan().cited.get("EXEC-001", [])
    assert not [s for s in cited if s.path == path]


@pytest.mark.parametrize("rule, says", [
    ("values: nope\n    named_by: {scheme: EXEC, field: line}", "vocabular"),
    ("values: lines\n    named_by: {scheme: NOPE, field: line}", "scheme"),
    ("values: lines\n    named_by: {scheme: EXEC, field: nope}", "nope"),
    ("values: lines\n    named_by: {scheme: EXEC, field: tags}", "topics"),
    ("values: lines\n    named_by: {scheme: EXEC, field: line, "
     "status: [Gone]}", "Gone"),
    ("values: lines\n    where: {status: [Gone]}\n"
     "    named_by: {scheme: EXEC, field: line}", "Gone"),
    ("values: topics\n    where: {status: [Active]}\n"
     "    named_by: {scheme: EXEC, field: tags}", "source"),
    ("values: lines\n    named_by: {scheme: EXEC, field: line}\n"
     "    colour: red", "colour"),
    ("values: lines", "named_by"),
])
def test_a_rule_that_could_not_hold_is_refused(tmp_path, monkeypatch, rule,
                                               says):
    """Checked at load (DP-001): a rule over a name that does not exist
    would report nothing, which reads as full coverage."""
    project(tmp_path, monkeypatch, f"coverage:\n  r:\n    {rule}\n")
    with pytest.raises(ValueError, match=says):
        config.current()


def test_a_rule_may_not_take_a_builtin_class_name(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch, RULE.replace("line_without_summary",
                                                "broken-chains"))
    with pytest.raises(ValueError, match="built-in"):
        config.current()


def test_the_lowering_is_one_stratified_program(tmp_path, monkeypatch):
    """Its answer comes from `logic.derive`, which refuses any program with
    other than one answer set (ADR-127)."""
    from luria import logic
    project(tmp_path, monkeypatch)
    assert "coverage" in logic.rules("coverage")
    assert logic.needs("coverage") == {"documents", "values"}
