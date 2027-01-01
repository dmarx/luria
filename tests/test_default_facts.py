# tests/test_default_facts.py
"""A field with a `default` is never absent (ADR-076), so the facts say the
default where a document leaves the field out (#410).

Each fixture has one document that omits the field, one that writes the
default and one that writes something else. Read raw, the first was missing
from every pattern over the field, and the report was empty: the same as a
report with nothing to say (DP-015).
"""
from __future__ import annotations

from pathlib import Path

from _config import merged
from luria import config, coverage, export, pattern_report
from luria.facts import facts

CONFIG = """
issue_url: https://example.test/issues/{n}
vocabularies:
  tiers: {unreviewed: not read yet, kept: read and kept, cut: read and cut}
  areas: {core: the middle, edge: the rim}
schemes:
  CLAIM:
    dir: record/claims.d
    fields:
      retention: {vocabulary: tiers, default: unreviewed}
      areas: {vocabulary: areas, many: true, default: [core, edge]}
      weight: {type: integer, default: 3}
      stage: {vocabulary: tiers}
    references:
      rests_on: {scheme: CLAIM, many: true, required: false, invariant: retention}
patterns:
  worklist:
    match: "(c:CLAIM {retention: 'unreviewed'})"
    report: true
  reviewed:
    match: "(c:CLAIM WHERE c.retention <> 'unreviewed')"
    report: true
  not_cut:
    match: "(c:CLAIM WHERE NOT c.retention IN ['cut'])"
    report: true
  weighty:
    match: "(c:CLAIM {weight: '3'})"
    report: true
  staged:
    match: "(c:CLAIM {stage: 'unreviewed'})"
    report: true
coverage:
  tier_unused:
    values: tiers
    named_by: {scheme: CLAIM, field: retention}
"""


def project(tmp_path: Path, monkeypatch) -> Path:
    (tmp_path / "luria.yaml").write_text(merged(CONFIG))
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    doc(tmp_path, 1)
    doc(tmp_path, 2, "retention: unreviewed\nareas: [edge]\nweight: 5\n")
    doc(tmp_path, 3, "retention: kept\nareas: []\nweight:\n")
    return tmp_path


def doc(root: Path, number: int, front: str = "") -> None:
    code = f"CLAIM-{number:03d}"
    path = root / "record" / "claims.d" / f"{code}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\nstatus: Active\ntitle: '{code}'\n"
                    f"date: '2026-01-01'\n{front}---\n\n# {code}: {code}\n\nBody.\n")


def values(field: str) -> set[tuple]:
    return {(f.args[0], *f.args[2:]) for f in facts(families=["values"])
            if f.predicate == "value" and f.args[1] == field}


def matched(name: str) -> list[str]:
    return [row.rsplit(": ", 1)[1]
            for row in pattern_report.findings().rows.get(name, [])]


def test_an_omitted_field_is_its_default_in_the_facts(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    assert values("retention") == {("CLAIM-001", 0, "unreviewed"),
                                   ("CLAIM-002", 0, "unreviewed"),
                                   ("CLAIM-003", 0, "kept")}


def test_every_element_of_a_list_default_and_an_integer_one(
        tmp_path, monkeypatch):
    """An empty list and an empty value are absent, as the contract reads
    them, so they are the default too."""
    project(tmp_path, monkeypatch)
    assert values("areas") == {("CLAIM-001", 0, "core"), ("CLAIM-001", 1, "edge"),
                               ("CLAIM-002", 0, "edge"),
                               ("CLAIM-003", 0, "core"), ("CLAIM-003", 1, "edge")}
    assert values("weight") == {("CLAIM-001", 0, "3"), ("CLAIM-002", 0, "5"),
                                ("CLAIM-003", 0, "3")}


def test_a_field_with_no_default_stays_absent(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    assert values("stage") == set()
    assert matched("staged") == []


def test_a_pattern_matches_the_documents_that_omit_the_field(
        tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    assert matched("worklist") == ["CLAIM-001", "CLAIM-002"]
    assert matched("weighty") == ["CLAIM-001", "CLAIM-003"]


def test_a_comparison_reads_the_default_too(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    assert matched("reviewed") == ["CLAIM-003"]
    assert matched("not_cut") == ["CLAIM-001", "CLAIM-002", "CLAIM-003"]


def test_a_coverage_rule_counts_a_document_read_as_the_value(
        tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    doc(root, 2, "retention: kept\n")
    config.reset()
    assert coverage.uncovered() == {"tier_unused": [("cut", "")]}


def test_an_invariant_compares_what_the_documents_are_read_as(
        tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    held = {f.args for f in facts(families=["documents"])
            if f.predicate == "holds"}
    assert ("CLAIM-001", "retention", "unreviewed") in held


def test_the_export_keeps_what_the_document_wrote(tmp_path, monkeypatch):
    """`luria export`'s `fields` table is the source's text, and a default
    is a convention of the config, not a value the document holds."""
    from luria.adr_index import load_scheme
    project(tmp_path, monkeypatch)
    first = load_scheme(config.current().schemes["CLAIM"])[0]
    assert "retention" not in {
        r[1] for r in export.field_rows(first.code, first.meta)}
