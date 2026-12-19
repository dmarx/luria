# tests/test_pattern_any_node.py
"""An unlabelled node in a `WHERE NOT`: any document a hop lands on.

A label alternation multiplies independently, so the successor exception
written across schemes — `WHERE NOT (w)-[:CITES]->(s:CLAIM|LEAD)
<-[:superseded_by]-(r)` — has variants (a CLAIM superseded by a LEAD)
that can never match, and they are refused. The successor's scheme is not
the pattern's to say: it is whatever the field holds. So inside a negation
a node may go unlabelled, and stands on any document. It is only where
hops land: no hop leaves it and it reads no field, since there is no
scheme to check either against (ADR-167, P5 of #448).

<!-- unresolved-ok-file: CLAIM-001, CLAIM-002, LEAD-001, LEAD-002, LEAD-003 — fixture codes -->
"""
from __future__ import annotations

from pathlib import Path

import pytest

from _config import merged
from luria import config, pattern_rules, ref_status
from luria.patterns import PatternError, parse

BASE = """
vocabularies:
  statuses:
    Active: in force
    Superseded: replaced
  lead-statuses:
    Open: being followed
    Dropped: abandoned
schemes:
  CLAIM:
    dir: record/claims.d
    output: docs/claims
    fields:
      status:
        vocabulary: statuses
        groups:
          retired: {tags: [Superseded]}
    references:
      superseded_by: {scheme: CLAIM, required: false}
  LEAD:
    dir: record/leads.d
    output: docs/leads
    active: Open
    fields:
      status:
        vocabulary: lead-statuses
        groups:
          retired: {tags: [Dropped]}
    references:
      superseded_by: {scheme: LEAD, required: false}
roles:
  working: [".claude/briefs/*.md"]
"""

FOLDERS = {"CLAIM": "claims.d", "LEAD": "leads.d"}
GATE = ("(w:working)-[:CITES]->(r:CLAIM|LEAD WHERE r.status IN retired) "
        "WHERE NOT (w)-[:CITES]->(s)<-[:superseded_by]-(r)")


def project(tmp_path: Path, monkeypatch, *extra) -> Path:
    (tmp_path / "luria.yaml").write_text(merged(BASE, *extra))
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    ref_status.forget_scan()
    return tmp_path


def write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def doc(root: Path, scheme: str, n: int, status: str, extra: str = "") -> None:
    code = f"{scheme}-{n:03d}"
    write(root, f"record/{FOLDERS[scheme]}/{code}.md",
          f"---\nstatus: {status}\ntitle: 'Doc {n}'\ndate: '2026-01-01'\n"
          f"{extra}---\n\n# {code}: Doc {n}\n\nBody.\n")


# --- parsing ----------------------------------------------------------------

def test_an_unbound_name_in_a_negation_is_any_document():
    p = parse("p", "(a:CLAIM) WHERE NOT (a)-[:superseded_by]->(s)")
    s = p.negations[0].nodes[1]
    assert (s.var, s.label, s.bound) == ("s", "", False)


def test_an_anonymous_node_in_a_negation_is_any_document():
    p = parse("p", "(a:CLAIM) WHERE NOT (a)-[:superseded_by]->()")
    assert p.negations[0].nodes[1].label == ""


def test_the_match_still_needs_a_label():
    with pytest.raises(PatternError, match="not bound"):
        parse("p", "(a:CLAIM)-[:superseded_by]->(s)")
    with pytest.raises(PatternError, match="needs a label"):
        parse("p", "(a:CLAIM)-[:superseded_by]->()")


@pytest.mark.parametrize("source", [
    "(a:CLAIM) WHERE NOT (s)-[:superseded_by]->(a)",
    "(a:CLAIM) WHERE NOT (a)<-[:superseded_by]-(s)",
    "(a:CLAIM) WHERE NOT (a)-[:superseded_by]->(s)-[:CITES]->(a)"])
def test_no_hop_leaves_an_unlabelled_node(source):
    with pytest.raises(PatternError, match="no hop leaves it"):
        parse("p", source)


@pytest.mark.parametrize("source", [
    "(a:CLAIM) WHERE NOT (a)-[:superseded_by]->(s {status: 'Active'})",
    "(a:CLAIM) WHERE NOT (a)-[:superseded_by]->(s WHERE s.status <> 'Active')"])
def test_an_unlabelled_node_reads_no_field(source):
    with pytest.raises(PatternError, match="reads no field"):
        parse("p", source)


def test_an_unlabelled_node_stands_on_any_document():
    text = pattern_rules.program({"p": parse(
        "p", "(a:CLAIM) WHERE NOT (a)-[:superseded_by]->(s)")})
    assert "stands(M0_1, _)" in text


# --- matching ---------------------------------------------------------------

def test_the_successor_exception_is_one_pattern_across_schemes(
        tmp_path, monkeypatch):
    """A brief citing a retired entry is excused when it also cites the
    entry's successor, in whichever scheme the successor lives."""
    root = project(tmp_path, monkeypatch, {"patterns": {
        "gate": {"match": GATE, "report": True}}})
    doc(root, "CLAIM", 1, "Superseded", "superseded_by: CLAIM-002\n")
    doc(root, "CLAIM", 2, "Active")
    doc(root, "LEAD", 1, "Dropped", "superseded_by: LEAD-002\n")
    doc(root, "LEAD", 2, "Open")
    doc(root, "LEAD", 3, "Dropped")
    write(root, ".claude/briefs/a.md",
          "See CLAIM-001 and CLAIM-002, LEAD-001 and LEAD-003.\n")
    assert pattern_rules.reported() == {"gate": [
        (".claude/briefs/a.md", "LEAD-001"),
        (".claude/briefs/a.md", "LEAD-003")]}


def test_a_code_in_a_pattern_ok_is_not_a_citation(tmp_path, monkeypatch):
    """Otherwise the acknowledgement would keep alive the very match it
    answers for, and could never go stale (the objection in ADR-131)."""
    from luria import pattern_report
    root = project(tmp_path, monkeypatch, {"patterns": {
        "gate": {"match": GATE, "report": True}}})
    doc(root, "LEAD", 3, "Dropped")
    write(root, ".claude/briefs/a.md",
          "<!-- pattern-ok: gate LEAD-003 — kept for the history -->\n")
    assert pattern_rules.reported() == {}
    found = pattern_report.findings()
    assert any("answers for no match" in s for s in found.stale), found.stale
