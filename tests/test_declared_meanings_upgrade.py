# tests/test_declared_meanings_upgrade.py
"""`luria upgrade declared-meanings`: each built-in meaning, declared.

It writes what each fallback in `builtin-meanings` reads, so that nothing
the record reports or renders changes:

- `pending: undecided`, with an `undecided` status group on each scheme
  whose vocabulary has `Proposed` or `Deferred`;
- `required_when: {status: [<retires_on>]}` on each successor field that
  states no status rule;
- an `in_force` (or `not_in_force`) status group on each scheme a view
  filters with `in_force=`, and the call rewritten to name it.

It is judged by one thing: afterwards the pending report selects the same
documents, the successor rule retires on the same statuses, the views
render the same text, and `builtin-meanings` has no rows.

<!-- unresolved-ok-file: ADR-001, ADR-002, ADR-003, NOTE-001, NOTE-002 — fixture codes -->
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from luria import (adr_index, adr_pending, builtin_meanings, config,
                   meanings_upgrade, statuses, views)
from test_builtin_meanings import BASE, TEMPLATE, project


def doc(root: Path, code: str, status: str, **fields) -> None:
    folder = {"ADR": "decisions.d", "NOTE": "notes.d"}[code.split("-")[0]]
    front = ["---", f"status: {status}", "title: 'Doc'", "date: '2026-01-01'"]
    for key, value in fields.items():
        front += [f"{key}:"] + [f"- {v}" for v in value]
    path = root / "record" / folder / f"{code}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(front + ["---", "", f"# {code}: Doc", "",
                                       "Body."]) + "\n")


def record(root: Path) -> None:
    doc(root, "ADR-001", "Active")
    doc(root, "ADR-002", "Proposed")
    doc(root, "ADR-003", "Superseded", superseded_by=["ADR-001"])
    doc(root, "NOTE-001", "Read")
    doc(root, "NOTE-002", "Skimmed")


def observed() -> tuple:
    """What the fallbacks decide, read through the readers themselves."""
    cfg = config.current()
    adr_index.forget_documents()
    pending = sorted(r.code for r in adr_pending.pending())
    retiring = {p: statuses.retiring(s) for p, s in cfg.schemes.items()}
    rendered = {str(k): v for k, v in views.outputs().items()}
    return pending, retiring, rendered


def upgraded(root: Path) -> dict:
    meanings_upgrade.run(root, dry_run=False)
    config.reset()
    return yaml.safe_load((root / "luria.yaml").read_text())


def test_nothing_reported_or_rendered_changes(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    record(root)
    before = observed()
    upgraded(root)
    assert observed() == before
    assert builtin_meanings.rows() == []


def test_it_declares_the_pending_group(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    record(root)
    data = upgraded(root)
    assert data["pending"] == "undecided"
    groups = data["schemes"]["ADR"]["fields"]["status"]["groups"]
    assert groups["undecided"]["tags"] == ["Proposed", "Deferred"]
    # NOTE's vocabulary has neither word, so it declares no group, and the
    # report covers it as it always did: with nothing to select.
    assert "undecided" not in (data["schemes"]["NOTE"]["fields"]["status"]
                               .get("groups") or {})


def test_it_declares_the_successor_rule(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    record(root)
    data = upgraded(root)
    for prefix in ("ADR", "NOTE"):
        ref = data["schemes"][prefix]["references"]["superseded_by"]
        assert ref["required_when"] == {"status": ["Superseded"]}


def test_it_rewrites_in_force_to_a_group(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    record(root)
    data = upgraded(root)
    text = (root / "record/views.d/BOOT.md.j2").read_text()
    assert "in_force" not in text.replace("'in_force'", "").replace(
        "'not_in_force'", "")
    assert """docs("ADR", group={'status': 'in_force'})""" in text
    assert "docs('NOTE', group={'status': 'not_in_force'})" in text
    adr = data["schemes"]["ADR"]["fields"]["status"]["groups"]
    note = data["schemes"]["NOTE"]["fields"]["status"]["groups"]
    assert adr["in_force"]["tags"] == ["Active"]
    assert note["not_in_force"]["tags"] == ["Skimmed", "Superseded"]


def test_a_new_violation_the_rule_creates_is_said(tmp_path, monkeypatch,
                                                 capsys):
    root = project(tmp_path, monkeypatch)
    record(root)
    doc(root, "NOTE-003", "Superseded")
    upgraded(root)
    out = capsys.readouterr().out
    assert "NOTE-003" in out and "superseded_by" in out


def test_it_runs_once(tmp_path, monkeypatch, capsys):
    root = project(tmp_path, monkeypatch)
    record(root)
    upgraded(root)
    before = (root / "luria.yaml").read_text()
    assert not meanings_upgrade.pending(root)
    meanings_upgrade.run(root, dry_run=False)
    assert (root / "luria.yaml").read_text() == before
    assert "nothing to do" in capsys.readouterr().out


def test_dry_run_writes_nothing(tmp_path, monkeypatch, capsys):
    root = project(tmp_path, monkeypatch)
    record(root)
    config_before = (root / "luria.yaml").read_text()
    assert meanings_upgrade.pending(root)
    meanings_upgrade.run(root, dry_run=True)
    assert (root / "luria.yaml").read_text() == config_before
    assert (root / "record/views.d/BOOT.md.j2").read_text() == TEMPLATE
    assert "would write" in capsys.readouterr().out


def test_a_group_of_that_name_saying_something_else_is_refused(
        tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, """
schemes:
  ADR:
    fields:
      status:
        groups:
          undecided: {tags: [Proposed]}
""")
    record(root)
    with pytest.raises(SystemExit, match="ADR already declares a "
                                         "`undecided` status group"):
        meanings_upgrade.run(root, dry_run=False)


def test_a_declared_pending_is_left_alone(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, """
pending: open
schemes:
  ADR:
    fields:
      status:
        groups:
          open: {tags: [Proposed]}
""")
    record(root)
    data = upgraded(root)
    assert data["pending"] == "open"
    assert "undecided" not in data["schemes"]["ADR"]["fields"]["status"][
        "groups"]
