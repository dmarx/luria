# tests/test_pattern_field_variants.py
"""`-[:rests_on|grounds]->` across schemes that hold different fields.

A record's dependence fields are spread over its schemes: on nucleation,
`rests_on` is on CLAIM, ARG and DISTINCTION, `grounds` on CLAIM and ARG,
`presupposes` on THEORY, QUESTION and LEAD. A field alternation used to be
refused unless every label variant declared every field, so a check on
"anything resting on a retired premise" had to be written once per group of
schemes, each its own class. Now each variant follows the alternated fields
its scheme declares, and lands where those fields can land. A variant is
refused only when it could never match: it holds none of the fields, or none
of them lands on the node the arrow reaches (ADR-167, P5c of #448).
"""
from __future__ import annotations

from pathlib import Path

import pytest

from _config import merged
from luria import config, pattern_rules, ref_status

BASE = """
vocabularies:
  st:
    Active: in force
    Superseded: replaced
schemes:
  CLAIM:
    dir: record/claims.d
    output: docs/claims
    fields:
      status: {vocabulary: st, groups: {retired: {tags: [Superseded]}}}
    references:
      rests_on: {scheme: CLAIM, many: true, required: false}
      grounds: {scheme: CASE, many: true, required: false}
  THEORY:
    dir: record/theories.d
    output: docs/theories
    fields:
      status: {vocabulary: st, groups: {retired: {tags: [Superseded]}}}
    references:
      presupposes: {scheme: THEORY, many: true, required: false}
  CASE:
    dir: record/cases.d
    output: docs/cases
    fields:
      status: {vocabulary: st, groups: {retired: {tags: [Superseded]}}}
"""

FOLDERS = {"CLAIM": "claims.d", "THEORY": "theories.d", "CASE": "cases.d"}
GATE = ("(d:CLAIM|THEORY)-[:rests_on|grounds|presupposes]->"
        "(p:CLAIM|THEORY|CASE WHERE p.status IN retired)")


def project(tmp_path: Path, monkeypatch, pattern: str) -> Path:
    (tmp_path / "luria.yaml").write_text(merged(BASE, {"patterns": {
        "premise": {"match": pattern, "report": True}}}))
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    ref_status.forget_scan()
    return tmp_path


def doc(root: Path, scheme: str, n: int, status: str, extra: str = "") -> None:
    code = f"{scheme}-{n:03d}"
    path = root / "record" / FOLDERS[scheme] / f"{code}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\nstatus: {status}\ntitle: 'Doc {n}'\n"
                    f"date: '2026-01-01'\n{extra}---\n\n# {code}: Doc {n}\n")


def test_each_variant_follows_the_fields_its_scheme_holds(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, GATE)
    doc(root, "CLAIM", 1, "Superseded")
    doc(root, "CASE", 1, "Superseded")
    doc(root, "THEORY", 1, "Superseded")
    doc(root, "CLAIM", 2, "Active",
        "rests_on: [CLAIM-001]\ngrounds: [CASE-001]\n")
    doc(root, "THEORY", 2, "Active", "presupposes: [THEORY-001]\n")
    assert pattern_rules.reported() == {"premise": [
        ("CLAIM-002", "CASE-001"), ("CLAIM-002", "CLAIM-001"),
        ("THEORY-002", "THEORY-001")]}


def test_a_variant_holding_none_of_the_fields_is_refused(tmp_path, monkeypatch):
    """CASE declares none of them, so the CASE variant could never match."""
    with pytest.raises(ValueError) as caught:
        project(tmp_path, monkeypatch,
                "(d:CLAIM|CASE)-[:rests_on|grounds]->(p:CLAIM)")
        config.current()
    assert ("`-[:rests_on|grounds]->`: none of rests_on, grounds is a "
            "reference CASE declares") in str(caught.value)


def test_a_variant_no_field_lands_on_is_refused(tmp_path, monkeypatch):
    """THEORY's `presupposes` holds THEORY codes, so it never lands on a
    CLAIM: that variant pair can never match."""
    with pytest.raises(ValueError) as caught:
        project(tmp_path, monkeypatch,
                "(d:THEORY)-[:rests_on|presupposes]->(p:CLAIM)")
        config.current()
    assert "never lands on `(p:CLAIM)`" in str(caught.value)


def test_a_single_field_still_names_itself(tmp_path, monkeypatch):
    with pytest.raises(ValueError) as caught:
        project(tmp_path, monkeypatch, "(d:CASE)-[:rests_on]->(p:CLAIM)")
        config.current()
    assert "`-[:rests_on]->` is not a reference CASE declares" in str(
        caught.value)
