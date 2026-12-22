# tests/test_retired_citations_upgrade.py
"""`luria upgrade retired-citations`: the built-in check, declared.

The built-in `retired-citations` class leaves core (ADR-167, phase 5 of
#448). A record that relied on it runs this upgrade, which writes the check
it had as configuration the record owns:

- a role over the files the reference scan reads;
- a `citable` group on each scheme's status field, holding the words the
  built-in treated as citable (`active` and `also_citable`);
- a reported pattern named `retired-citations`, so `fail_on`, `mute` and
  `baseline` entries naming the class still name it.

It also rewrites each `inactive-ok: X` as `pattern-ok: retired-citations X`.
The upgrade is judged by one thing: the pattern's rows afterwards are
exactly the (file, code) pairs the built-in reported before.

<!-- unresolved-ok-file: ADR-001, ADR-002, ADR-003, NOTE-001 — fixture codes -->
"""
from __future__ import annotations

from pathlib import Path

import pytest

from _config import merged
from luria import config, pattern_report, pattern_rules, ref_status
from luria import retired_upgrade

BASE = """
code:
  globs: ["src/*.py"]
vocabularies:
  statuses:
    Active: in force
    Proposed: not yet
    Deferred: waiting
    Superseded: replaced
schemes:
  ADR:
    dir: record/decisions.d
    output: docs/decisions
    also_citable: [Deferred]
    fields:
      status: {vocabulary: statuses}
  NOTE:
    dir: record/notes.d
    output: docs/notes
    active: Read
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


def doc(root: Path, code: str, status: str, body: str = "Body.") -> None:
    folder = {"ADR": "decisions.d", "NOTE": "notes.d"}[code.split("-")[0]]
    write(root, f"record/{folder}/{code}.md",
          f"---\nstatus: {status}\ntitle: 'Doc'\ndate: '2026-01-01'\n---\n\n"
          f"# {code}: Doc\n\n{body}\n")


FAR = "\n\nfiller\n" * 3


def record(root: Path) -> None:
    doc(root, "ADR-001", "Superseded")
    doc(root, "ADR-002", "Active")
    doc(root, "ADR-003", "Proposed")
    doc(root, "ADR-004", "Deferred")
    doc(root, "NOTE-001", "Skimmed")
    # Acknowledged: converted.
    write(root, "docs/a.md",
          "<!-- inactive-ok: ADR-001 until 2027-01-01 — the history -->\n"
          "ADR-001 was the first try; ADR-003 is still open.\n")
    # A line acknowledgement with a loud site further down: ADR-001 is a
    # finding in this file before, so it must stay one after.
    write(root, "docs/b.md",
          "<!-- inactive-ok: ADR-001, ADR-003 — this line only -->\n"
          "See ADR-001 and ADR-003." + FAR + "Then ADR-001 again.\n")
    # Stale before (ADR-002 is in force): stale after.
    write(root, "docs/c.md",
          "<!-- inactive-ok: ADR-002 — it went Active -->\nSee ADR-002.\n")
    # Code, and a citable `also_citable` status, and a free-form status.
    write(root, "src/m.py",
          "# inactive-ok: ADR-001 — the function this replaced\n"
          "X = 'ADR-001'  # and ADR-004, NOTE-001\n")


def legacy(root: Path) -> set[tuple[str, str]]:
    return retired_upgrade.legacy_rows()


def rows() -> set[tuple[str, str]]:
    config.reset()
    ref_status.forget_scan()
    found = pattern_report.findings()
    out = set()
    for line in found.rows.get("retired-citations", ()):
        where, codes = line.split(": ", 1)
        out |= {(where, c) for c in codes.split(", ")}
    return out


# --- what it writes ---------------------------------------------------------

def test_it_declares_the_role_the_groups_and_the_pattern(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    record(root)
    retired_upgrade.run(root, dry_run=False)
    cfg = config.load(root)
    assert cfg.roles["scanned"].scanned
    groups = {s: {g.name: g.tags for g in cfg.schemes[s].tag_groups}
              for s in ("ADR", "NOTE")}
    assert groups == {"ADR": {"citable": frozenset({"Active", "Deferred"})},
                      "NOTE": {"citable": frozenset({"Read"})}}
    pattern = cfg.patterns["retired-citations"]
    assert pattern.report
    assert pattern.match == ("(w:scanned)-[:CITES]->"
                             "(r:ADR|NOTE WHERE NOT r.status IN citable)")


def test_each_acknowledgement_is_rewritten_for_the_pattern(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    record(root)
    retired_upgrade.run(root, dry_run=False)
    assert (root / "docs/a.md").read_text().startswith(
        "<!-- pattern-ok: retired-citations ADR-001 until 2027-01-01 — "
        "the history -->\n")
    assert (root / "src/m.py").read_text().startswith(
        "# pattern-ok: retired-citations ADR-001 — the function this "
        "replaced\n")
    # ADR-001 was loud in b.md, so only ADR-003 is acknowledged now.
    assert (root / "docs/b.md").read_text().startswith(
        "<!-- pattern-ok: retired-citations ADR-003 — this line only -->\n")


def test_an_acknowledgement_in_the_config_itself_keeps_the_config_write(
        tmp_path, monkeypatch, capsys):
    """luria.yaml is a scanned file too. Its directives were rewritten from
    the text on disk and written after the new config, so the role, the
    groups and the pattern were lost while the upgrade said it wrote them."""
    root = project(tmp_path, monkeypatch,
                   'code:\n  globs: ["src/*.py", "luria.yaml"]\n')
    record(root)
    cfg_path = root / "luria.yaml"
    cfg_path.write_text(
        "# inactive-ok: ADR-001 — the config names the decision it replaced\n"
        "# ADR-001 chose the old layout.\n" + cfg_path.read_text())
    retired_upgrade.run(root, dry_run=False)
    text = cfg_path.read_text()
    assert text.startswith("# pattern-ok: retired-citations ADR-001 — the "
                           "config names the decision it replaced\n")
    config.reset()
    cfg = config.load(root)
    assert "retired-citations" in cfg.patterns
    assert cfg.roles["scanned"].scanned
    assert {g.name for g in cfg.schemes["ADR"].tag_groups} == {"citable"}
    capsys.readouterr()
    retired_upgrade.run(root, dry_run=False)
    assert "nothing to do" in capsys.readouterr().out


def test_a_directive_left_naming_nothing_is_removed(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    record(root)
    write(root, "docs/b.md",
          "<!-- inactive-ok: ADR-001 — this line only -->\n"
          "See ADR-001." + FAR + "Then ADR-001 again.\n")
    retired_upgrade.run(root, dry_run=False)
    assert (root / "docs/b.md").read_text().startswith("See ADR-001.")


# --- what it keeps ----------------------------------------------------------

def test_the_pattern_reports_exactly_what_the_built_in_did(tmp_path,
                                                           monkeypatch):
    root = project(tmp_path, monkeypatch)
    record(root)
    before = legacy(root)
    assert before == {("docs/a.md", "ADR-003"), ("docs/b.md", "ADR-001"),
                      ("src/m.py", "NOTE-001")}
    retired_upgrade.run(root, dry_run=False)
    assert rows() == before


def test_staleness_survives_the_rewrite(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    record(root)
    retired_upgrade.run(root, dry_run=False)
    config.reset()
    ref_status.forget_scan()
    stale = pattern_report.findings().stale
    assert len(stale) == 1 and stale[0].startswith("docs/c.md:1:"), stale


def test_dry_run_writes_nothing(tmp_path, monkeypatch, capsys):
    root = project(tmp_path, monkeypatch)
    record(root)
    before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
    retired_upgrade.run(root, dry_run=True)
    assert {p: p.read_bytes() for p in root.rglob("*")
            if p.is_file() and p in before} == before
    out = capsys.readouterr().out
    assert "would write luria.yaml" in out and "docs/a.md" in out


def test_it_runs_once(tmp_path, monkeypatch, capsys):
    root = project(tmp_path, monkeypatch)
    record(root)
    assert retired_upgrade.pending(root)
    retired_upgrade.run(root, dry_run=False)
    config.reset()
    assert not retired_upgrade.pending(root)
    retired_upgrade.run(root, dry_run=False)
    assert "nothing to do" in capsys.readouterr().out


def test_a_record_with_nothing_to_carry_is_not_pending(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    doc(root, "ADR-002", "Active")
    write(root, "docs/a.md", "See ADR-002.\n")
    assert not retired_upgrade.pending(root)


def test_a_record_naming_the_class_in_fail_on_can_still_upgrade(
        tmp_path, monkeypatch):
    """Without the class the record does not load; the upgrade reads it
    through the configuration it is about to write."""
    root = project(tmp_path, monkeypatch,
                   {"lint": {"fail_on": ["retired-citations"]}})
    record(root)
    retired_upgrade.run(root, dry_run=False)
    assert "retired-citations" in config.load(root).fail_on


def test_a_citable_group_saying_something_else_is_refused(tmp_path,
                                                          monkeypatch):
    root = project(tmp_path, monkeypatch, {"schemes": {"ADR": {"fields": {
        "status": {"groups": {"citable": {"tags": ["Proposed"]}}}}}}})
    record(root)
    with pytest.raises(SystemExit, match="ADR already declares a `citable`"):
        retired_upgrade.run(root, dry_run=False)


def test_an_argument_never_read_as_a_code_is_carried_and_said(
        tmp_path, monkeypatch, capsys):
    """An argument that is not code-shaped — `ADR001`, a typo — was never a
    code to `inactive-ok`, so it excused nothing, and nothing said so. It is
    kept as written, and named. (A prefix longer than ten letters was the
    case that found this, until every reader shared `config.PREFIX`.)"""
    root = project(tmp_path, monkeypatch)
    record(root)
    write(root, "docs/d.md",
          "<!-- inactive-ok: ADR-001 ADR001 — both -->\nSee ADR-001.\n")
    retired_upgrade.run(root, dry_run=False)
    assert (root / "docs/d.md").read_text().startswith(
        "<!-- pattern-ok: retired-citations ADR-001 ADR001 — both -->")
    assert "docs/d.md:1: `ADR001` was never read as a code" in \
        capsys.readouterr().out
