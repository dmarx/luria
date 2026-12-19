# tests/test_pattern_cites.py
"""`-[:CITES]->` and role labels in a pattern: prose citations as edges a
record can match and report (ADR-tmp2q8cm, phase 2 of #448).

The shape this exists for is nucleation's working-documents gate: a
retired entry cited from a brief, a skill or a view template. Written as a
pattern, the gate is configuration, and the record says which statuses
are retired and which files are working documents.

<!-- unresolved-ok-file: CLAIM-001, CLAIM-002, CLAIM-003 — fixture codes -->
"""
from __future__ import annotations

from pathlib import Path

import pytest

from _config import merged
from luria import config, lint, pattern_report, pattern_rules, ref_status
from luria.patterns import parse

BASE = """
schemes:
  CLAIM:
    dir: record/claims.d
    output: docs/claims
    references:
      superseded_by: {scheme: CLAIM, many: true, required: false}
roles:
  working: [".claude/briefs/*.md"]
"""

GATE = """
patterns:
  retired_in_working:
    match: "(w:working)-[:CITES]->(r:CLAIM WHERE r.status IN ['Superseded', 'Rejected'])"
    report: true
"""


def project(tmp_path: Path, monkeypatch, *extra) -> Path:
    (tmp_path / "luria.yaml").write_text(merged(BASE, *extra))
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    ref_status.forget_scan()
    return tmp_path


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def claim(root: Path, n: int, status: str, body: str = "Body.",
          extra: str = "") -> Path:
    code = f"CLAIM-{n:03d}"
    return write(root, f"record/claims.d/{code}.md",
                 f"---\nstatus: {status}\ntitle: 'Claim {n}'\n"
                 f"date: '2026-01-01'\n{extra}---\n\n# {code}: Claim {n}\n\n"
                 f"{body}\n")


def shaped(root: Path) -> None:
    """CLAIM-001 was superseded by CLAIM-002; CLAIM-003 is Proposed. One
    brief cites the retired claim, another the Proposed one, and a file no
    role names cites the retired claim too."""
    claim(root, 1, "Superseded", extra="superseded_by:\n- CLAIM-002\n")
    claim(root, 2, "Active", body="Replaces CLAIM-001.")
    claim(root, 3, "Proposed")
    write(root, ".claude/briefs/old.md", "Follow CLAIM-001.\n")
    write(root, ".claude/briefs/new.md", "Follow CLAIM-003.\n")
    write(root, "notes/elsewhere.md", "CLAIM-001 was the old rule.\n")


def test_a_role_node_matches_the_files_the_role_names(tmp_path, monkeypatch):
    """Fired on the gate's shape (DP-006): the brief citing the retired
    claim matches; the brief citing a Proposed one and the file outside the
    role do not."""
    root = project(tmp_path, monkeypatch, GATE)
    shaped(root)
    assert pattern_rules.reported() == {
        "retired_in_working": [(".claude/briefs/old.md", "CLAIM-001")]}


def test_a_document_cites_another_by_prose(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, """
patterns:
  mentions_retired:
    match: "(a:CLAIM)-[:CITES]->(r:CLAIM {status: 'Superseded'})"
    report: true
""")
    shaped(root)
    assert pattern_rules.reported() == {
        "mentions_retired": [("CLAIM-002", "CLAIM-001")]}


def test_the_successor_exception_is_a_where_not(tmp_path, monkeypatch):
    """simple-substrate's rule: a retired entry cited beside one of its
    successors is history, not a finding."""
    root = project(tmp_path, monkeypatch, """
patterns:
  retired_in_working:
    match: >-
      (w:working)-[:CITES]->(r:CLAIM {status: 'Superseded'})
      WHERE NOT (w)-[:CITES]->(s:CLAIM)<-[:superseded_by]-(r)
    report: true
""")
    shaped(root)
    write(root, ".claude/briefs/history.md",
          "CLAIM-001 was replaced by CLAIM-002.\n")
    assert pattern_rules.reported() == {
        "retired_in_working": [(".claude/briefs/old.md", "CLAIM-001")]}


def test_a_file_first_row_is_reported_at_the_file(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, GATE)
    shaped(root)
    found = pattern_report.findings()
    assert found.rows == {"retired_in_working": [
        ".claude/briefs/old.md: CLAIM-001"]}


def test_the_file_acknowledges_its_own_row(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, GATE)
    shaped(root)
    write(root, ".claude/briefs/old.md",
          "<!-- pattern-ok: retired_in_working — quoted as history -->\n"
          "Follow CLAIM-001.\n")
    found = pattern_report.findings()
    assert (found.rows, found.acknowledged, found.stale) == ({}, 1, [])


def test_a_pattern_without_cites_reads_no_citations(tmp_path, monkeypatch):
    """The scan is the expensive family: a record whose patterns never
    name it does not pay for it."""
    plain = {"p": parse("p", "(c:CLAIM)-[:superseded_by]->(d:CLAIM)")}
    assert "citations" not in pattern_rules.families(plain, roles=())
    cited = {"p": parse("p", "(a:CLAIM)-[:CITES]->(b:CLAIM)")}
    assert "citations" in pattern_rules.families(cited, roles=())
    role = {"p": parse("p", "(w:working)")}
    assert "citations" in pattern_rules.families(role, roles={"working"})


# --- refusals ---------------------------------------------------------------

@pytest.mark.parametrize("match, says", [
    ("(c:CLAIM)-[:CITES]->(w:working)",
     "a file is not cited by code"),
    ("(w:working {status: 'Active'})",
     "a file has no frontmatter"),
    ("(w:working)-[:superseded_by]->(c:CLAIM)",
     "a file holds no reference fields"),
    ("(w:nobody)-[:CITES]->(c:CLAIM)",
     "nobody is not a declared scheme or role"),
])
def test_a_pattern_a_file_cannot_satisfy_is_refused(
        tmp_path, monkeypatch, match, says):
    with pytest.raises(ValueError) as caught:
        project(tmp_path, monkeypatch, {"patterns": {"p": match}})
        config.current()
    assert says in str(caught.value)


def test_a_reference_field_named_cites_is_refused(tmp_path, monkeypatch):
    with pytest.raises(ValueError) as caught:
        project(tmp_path, monkeypatch, """
schemes:
  CLAIM:
    references:
      CITES: {scheme: CLAIM, many: true, required: false}
""")
        config.current()
    assert "`CITES` is the prose-citation hop" in str(caught.value)


def test_a_lint_reports_the_class(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, GATE)
    shaped(root)
    sections = {n: rows for n, _, rows in lint.status_sections()}
    assert sections["retired_in_working"] == [
        ".claude/briefs/old.md: CLAIM-001"]
