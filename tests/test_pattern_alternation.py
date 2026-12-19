# tests/test_pattern_alternation.py
"""`(r:CLAIM|LEAD)`: one pattern over several schemes, as Cypher writes a
label alternation (ADR-167, P5 of #448).

A node has one label, so a check across sixteen schemes was sixteen
patterns, repeating the same shape once per scheme. That is a
hand-maintained projection that drifts when a scheme is added (DP-003).
An alternation is read as one variant per label, each checked and lowered
exactly as a single-label pattern is, so a group resolves in each scheme's
own words and a refusal names the scheme it is about.

<!-- unresolved-ok-file: CLAIM-001, CLAIM-002, LEAD-001, LEAD-002 — fixture codes -->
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
    Proposed: not yet decided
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
      rests_on: {scheme: [CLAIM, LEAD], many: true, required: false}
  LEAD:
    dir: record/leads.d
    output: docs/leads
    active: Open
    fields:
      status:
        vocabulary: lead-statuses
        groups:
          retired: {tags: [Dropped]}
  NOTE:
    dir: record/notes.d
    output: docs/notes
roles:
  working: [".claude/briefs/*.md"]
"""

FOLDERS = {"CLAIM": "claims.d", "LEAD": "leads.d", "NOTE": "notes.d"}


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

def test_an_alternation_is_one_variant_per_label():
    p = parse("p", "(r:CLAIM|LEAD)")
    assert p.first.labels == ("CLAIM", "LEAD")
    assert p.first.label == "CLAIM|LEAD"
    assert [v.first.label for v in p.each] == ["CLAIM", "LEAD"]


def test_a_single_label_pattern_is_its_own_only_variant():
    p = parse("p", "(r:CLAIM)")
    assert p.each == (p,)


def test_a_bare_reference_follows_its_variants_label():
    p = parse("p", "(a:CLAIM|LEAD) WHERE NOT (a)-[:rests_on]->(b:CLAIM)")
    assert [v.negations[0].nodes[0].label for v in p.each] == ["CLAIM", "LEAD"]


def test_variants_multiply_across_nodes():
    p = parse("p", "(a:CLAIM|LEAD)-[:rests_on]->(b:CLAIM|LEAD)")
    assert [(v.first.label, v.last.label) for v in p.each] == [
        ("CLAIM", "CLAIM"), ("CLAIM", "LEAD"),
        ("LEAD", "CLAIM"), ("LEAD", "LEAD")]


def test_a_label_named_twice_is_refused():
    with pytest.raises(PatternError) as caught:
        parse("p", "(r:CLAIM|CLAIM)")
    assert "names CLAIM twice" in str(caught.value)


def test_too_many_variants_are_refused():
    labels = "|".join(f"L{i}" for i in range(17))
    with pytest.raises(PatternError) as caught:
        parse("p", f"(a:{labels})-[:x]->(b:{labels})")
    assert "289 variants" in str(caught.value)


def test_a_single_label_program_is_unchanged():
    """The lowering of a pattern with no alternation is the text it was, so
    every solve already cached stays valid."""
    text = pattern_rules.program({"p": parse("p", "(c:CLAIM)")})
    assert "pat0_m(" in text and "pat0_0" not in text


# --- matching ---------------------------------------------------------------

def test_an_alternation_matches_in_every_scheme(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, {"patterns": {"gone": {
        "match": "(r:CLAIM|LEAD WHERE r.status IN retired)", "report": True}}})
    doc(root, "CLAIM", 1, "Superseded")
    doc(root, "CLAIM", 2, "Active")
    doc(root, "LEAD", 1, "Dropped")
    doc(root, "LEAD", 2, "Open")
    assert pattern_rules.reported() == {
        "gone": [("CLAIM-001",), ("LEAD-001",)]}


def test_the_gate_is_one_pattern_across_schemes(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, {"patterns": {"gate": {
        "match": "(w:working)-[:CITES]->"
                 "(r:CLAIM|LEAD WHERE r.status IN retired)",
        "report": True}}})
    doc(root, "CLAIM", 1, "Superseded")
    doc(root, "LEAD", 1, "Dropped")
    doc(root, "LEAD", 2, "Open")
    write(root, ".claude/briefs/a.md", "See CLAIM-001, LEAD-001 and LEAD-002.\n")
    assert pattern_rules.reported() == {"gate": [
        (".claude/briefs/a.md", "CLAIM-001"),
        (".claude/briefs/a.md", "LEAD-001")]}


# --- refusals ---------------------------------------------------------------

def test_a_group_one_scheme_lacks_is_refused_naming_it(tmp_path, monkeypatch):
    with pytest.raises(ValueError) as caught:
        project(tmp_path, monkeypatch, {"patterns": {
            "p": "(r:CLAIM|NOTE WHERE r.status IN retired)"}})
        config.current()
    assert "NOTE declares no groups on `status`" in str(caught.value)


def test_an_unknown_label_in_an_alternation_is_refused(tmp_path, monkeypatch):
    with pytest.raises(ValueError) as caught:
        project(tmp_path, monkeypatch, {"patterns": {"p": "(r:CLAIM|NOPE)"}})
        config.current()
    assert "NOPE is not a declared scheme or role" in str(caught.value)


def test_a_hop_one_variant_cannot_take_is_refused(tmp_path, monkeypatch):
    """LEAD declares no `rests_on`, so the LEAD variant could never match."""
    with pytest.raises(ValueError) as caught:
        project(tmp_path, monkeypatch, {"patterns": {
            "p": "(a:CLAIM|LEAD)-[:rests_on]->(b:CLAIM)"}})
        config.current()
    assert "`-[:rests_on]->` is not a reference LEAD declares" in str(caught.value)
