# tests/test_retired_premises_upgrade.py
"""`luria upgrade retired-premises`: the built-in reliance check, declared.

The built-in `unbounded-acknowledgements` class leaves core (ADR-167, P5c
of #448). It read "retired" from built-in words — not `active`, and not
`Proposed` or `Deferred` — and flagged an acknowledgement of a retired
premise the acknowledging document depends on that carried no `until`. The
upgrade writes the check as configuration the record owns:

- a `retired` group on each target scheme's status field, holding what the
  built-in read as retired;
- a reported pattern, `retired-premises`, over the `reliance` fields from
  the schemes that hold them, declared `acknowledgement: dated`;
- the pattern's name added to each `pattern-ok` naming a premise its
  document depends on, so a dated acknowledgement still answers;
- the old class's dial entries carried to the pattern.

The pattern reports every dependence on a retired premise that no dated
acknowledgement answers for — what #448 asked for, and stricter than the
class, which saw only the undated acknowledgements.

<!-- unresolved-ok-file: CLAIM-001, CLAIM-002, CLAIM-003, LIT-001, LIT-002, THEORY-001, THEORY-002 — fixture codes -->
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from _config import merged
from luria import config, pattern_report, premises_upgrade, ref_status

BASE = """
vocabularies:
  statuses:
    Active: in force
    Proposed: not yet
    Deferred: waiting
    Superseded: replaced
    Unavailable: gone
schemes:
  CLAIM:
    dir: record/claims.d
    output: docs/claims
    fields:
      status: {vocabulary: statuses}
    references:
      rests_on: {scheme: CLAIM, many: true, required: false}
      grounds: {scheme: LIT, many: true, required: false}
  LIT:
    dir: record/lit.d
    output: docs/lit
    fields:
      status: {vocabulary: statuses}
  THEORY:
    dir: record/theories.d
    output: docs/theories
    fields:
      status: {vocabulary: statuses}
    references:
      presupposes: {scheme: THEORY, many: true, required: false}
reliance: [rests_on, grounds, presupposes]
patterns:
  old_check:
    match: "(c:CLAIM|THEORY)-[:rests_on|presupposes]->(p:CLAIM|THEORY {status: 'Superseded'})"
    report: true
"""

FOLDERS = {"CLAIM": "claims.d", "LIT": "lit.d", "THEORY": "theories.d"}
MATCH = ("(d:CLAIM|THEORY)-[:rests_on|grounds|presupposes]->"
         "(p:CLAIM|LIT|THEORY WHERE p.status IN retired)")


def project(tmp_path: Path, monkeypatch, *extra) -> Path:
    (tmp_path / "luria.yaml").write_text(merged(BASE, *extra))
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    ref_status.forget_scan()
    return tmp_path


def doc(root: Path, code: str, status: str, body: str = "Body.",
        **fields) -> Path:
    front = ["---", f"status: {status}", "title: 'Doc'", "date: '2026-01-01'"]
    for key, value in fields.items():
        front += [f"{key}:"] + [f"- {v}" for v in value]
    front += ["---", "", f"# {code}: Doc", "", body]
    path = root / "record" / FOLDERS[code.split("-")[0]] / f"{code}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(front) + "\n")
    return path


def record(root: Path) -> None:
    doc(root, "CLAIM-001", "Superseded")
    doc(root, "CLAIM-002", "Proposed")
    doc(root, "LIT-001", "Unavailable")
    doc(root, "LIT-002", "Active")
    doc(root, "THEORY-001", "Superseded")
    # Dated: the old class was satisfied, and so is the pattern.
    doc(root, "CLAIM-003", "Active",
        "<!-- pattern-ok-file: old_check CLAIM-001 until 2099-01-01 — "
        "moving off it -->\n\nBody.",
        rests_on=["CLAIM-001", "CLAIM-002"], grounds=["LIT-001", "LIT-002"])
    # Undated: the old class's one row, and the pattern's stale directive.
    doc(root, "THEORY-002", "Active",
        "<!-- pattern-ok-file: old_check THEORY-001 — still read -->\n\nBody.",
        presupposes=["THEORY-001"])


def upgraded(root: Path) -> dict:
    premises_upgrade.run(root, dry_run=False)
    config.reset()
    ref_status.forget_scan()
    return yaml.safe_load((root / "luria.yaml").read_text())


def test_it_declares_the_groups_and_the_pattern(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    record(root)
    data = upgraded(root)
    for prefix in ("CLAIM", "LIT", "THEORY"):
        group = data["schemes"][prefix]["fields"]["status"]["groups"]["retired"]
        assert sorted(group["tags"]) == ["Superseded", "Unavailable"]
    pattern = data["patterns"]["retired-premises"]
    assert pattern["match"] == MATCH
    assert pattern["report"] is True
    assert pattern["acknowledgement"] == "dated"


def test_an_acknowledgement_naming_a_premise_names_the_pattern(tmp_path,
                                                              monkeypatch):
    root = project(tmp_path, monkeypatch)
    record(root)
    upgraded(root)
    text = (root / "record/claims.d/CLAIM-003.md").read_text()
    assert ("pattern-ok-file: retired-premises, old_check CLAIM-001 "
            "until 2099-01-01 — moving off it") in text


def test_the_pattern_reports_each_unanswered_dependence(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    record(root)
    upgraded(root)
    found = pattern_report.findings()
    assert found.rows["retired-premises"] == [
        "record/claims.d/CLAIM-003.md: CLAIM-003 — with LIT-001",
        "record/theories.d/THEORY-002.md: THEORY-002 — with THEORY-001"]
    # The undated acknowledgement the class reported is still reported.
    [stale] = [s for s in found.stale if "THEORY-002" in s]
    assert "until <date>" in stale


def test_a_fail_on_with_rows_becomes_a_baseline(tmp_path, monkeypatch,
                                               capsys):
    root = project(tmp_path, monkeypatch, """
lint:
  fail_on: [unbounded-acknowledgements, broken-chains]
  mute: []
""")
    record(root)
    data = upgraded(root)
    assert data["lint"]["fail_on"] == ["broken-chains"]
    assert data["lint"]["baseline"] == {"retired-premises": 2}
    assert "baseline" in capsys.readouterr().out


def test_a_fail_on_with_no_rows_stays_a_fail_on(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, """
lint:
  fail_on: [unbounded-acknowledgements]
""")
    doc(root, "CLAIM-001", "Superseded")
    doc(root, "CLAIM-003", "Active",
        "<!-- pattern-ok-file: old_check CLAIM-001 until 2099-01-01 — "
        "moving off it -->\n\nBody.", rests_on=["CLAIM-001"])
    data = upgraded(root)
    assert data["lint"]["fail_on"] == ["retired-premises"]
    assert "baseline" not in data["lint"]


def test_a_mute_is_carried(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, """
lint:
  mute: [unbounded-acknowledgements]
""")
    record(root)
    data = upgraded(root)
    assert data["lint"]["mute"] == ["retired-premises"]


def test_it_runs_once(tmp_path, monkeypatch, capsys):
    root = project(tmp_path, monkeypatch)
    record(root)
    upgraded(root)
    before = (root / "luria.yaml").read_text()
    premises_upgrade.run(root, dry_run=False)
    assert (root / "luria.yaml").read_text() == before
    assert "nothing to do" in capsys.readouterr().out
    assert not premises_upgrade.pending(root)


def test_dry_run_writes_nothing(tmp_path, monkeypatch, capsys):
    root = project(tmp_path, monkeypatch)
    record(root)
    before = (root / "luria.yaml").read_text()
    premises_upgrade.run(root, dry_run=True)
    assert (root / "luria.yaml").read_text() == before
    assert "would write" in capsys.readouterr().out
    assert premises_upgrade.pending(root)


def test_a_record_without_reliance_has_nothing_to_do(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    (root / "luria.yaml").write_text(
        (root / "luria.yaml").read_text().replace(
            "reliance:\n- rests_on\n- grounds\n- presupposes\n", ""))
    config.reset()
    record(root)
    assert not premises_upgrade.pending(root)


def test_a_retired_group_saying_something_else_is_refused(tmp_path,
                                                         monkeypatch):
    root = project(tmp_path, monkeypatch, """
schemes:
  LIT:
    fields:
      status:
        groups:
          retired: {tags: [Superseded]}
""")
    record(root)
    with pytest.raises(SystemExit, match="LIT already declares a `retired`"):
        premises_upgrade.run(root, dry_run=False)


def test_a_retired_group_saying_the_same_is_reused(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, """
schemes:
  LIT:
    fields:
      status:
        groups:
          retired: {tags: [Unavailable, Superseded], blurb: mine}
""")
    record(root)
    data = upgraded(root)
    group = data["schemes"]["LIT"]["fields"]["status"]["groups"]["retired"]
    assert group["blurb"] == "mine"


def test_it_waits_for_the_citation_upgrade(tmp_path, monkeypatch):
    """Run first, it would find the dated acknowledgements still written as
    `inactive-ok`, carry none of them, and report their dependences — and
    the citation upgrade would then rewrite them for its own pattern only.
    On nucleation: 50 rows in this order, 36 in the other."""
    root = project(tmp_path, monkeypatch)
    record(root)
    doc(root, "CLAIM-004", "Active",
        "<!-- inactive-ok: CLAIM-001 until 2099-01-01 — moving off it -->\n"
        "Rests on CLAIM-001.", rests_on=["CLAIM-001"])
    with pytest.raises(SystemExit,
                       match="run `luria upgrade retired-citations` first"):
        premises_upgrade.run(root, dry_run=False)
    assert not premises_upgrade.pending(root)
