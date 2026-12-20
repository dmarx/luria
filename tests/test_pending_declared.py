# tests/test_pending_declared.py
"""`pending: <group>` declares which statuses the pending report selects
(ADR-167 point 7, phase 3 of #448).

"Undecided" was `("Proposed", "Deferred")` in luria's code, true of the
default vocabulary and of nothing else. Declared, the report covers each
scheme whose status field has the named group, says which schemes it does
not cover, and quotes the record's own words. Undeclared, the report
selects nothing, and says so.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from _config import merged
from luria import adr_pending, config, reports

STATUSES = """
vocabularies:
  statuses:
    Active: in force
    Proposed: not yet decided
    Deferred: set aside
    Superseded: replaced
    Rejected: decided against
  lead-statuses:
    Open: being followed
    Parked: waiting on something
    Done: finished
"""

BASE = STATUSES + """
schemes:
  CLAIM:
    dir: record/claims.d
    output: docs/claims
    fields:
      status:
        vocabulary: statuses
        groups:
          open: {tags: [Proposed]}
  LEAD:
    dir: record/leads.d
    output: docs/leads
    fields:
      status:
        vocabulary: lead-statuses
        groups:
          open: {tags: [Open, Parked]}
  NOTE:
    dir: record/notes.d
    output: docs/notes
    fields:
      status:
        vocabulary: statuses
"""

FOLDERS = {"CLAIM": "claims.d", "LEAD": "leads.d", "NOTE": "notes.d"}


def project(tmp_path: Path, monkeypatch, *extra) -> Path:
    (tmp_path / "luria.yaml").write_text(merged(BASE, *extra))
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    return tmp_path


def doc(root: Path, scheme: str, number: int, status: str) -> None:
    code = f"{scheme}-{number:03d}"
    path = root / "record" / FOLDERS[scheme] / f"{code}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\nstatus: {status}\ntitle: 'Doc {number}'\n"
                    f"date: '2026-01-01'\n---\n\n# {code}: Doc {number}\n\n"
                    "Body.\n")


def filed(root: Path) -> None:
    doc(root, "CLAIM", 1, "Proposed")
    doc(root, "CLAIM", 2, "Deferred")
    doc(root, "CLAIM", 3, "Active")
    doc(root, "LEAD", 1, "Open")
    doc(root, "LEAD", 2, "Parked")
    doc(root, "LEAD", 3, "Done")
    doc(root, "NOTE", 1, "Proposed")


def codes() -> set[str]:
    return {r.code for r in adr_pending.pending()}


def test_undeclared_selects_nothing(tmp_path, monkeypatch):
    """luria knows no word that means undecided (ADR-167)."""
    root = project(tmp_path, monkeypatch)
    filed(root)
    assert config.current().pending == ""
    assert codes() == set()


def test_declared_selects_each_schemes_own_group(tmp_path, monkeypatch):
    """CLAIM's `open` holds Proposed alone, so the Deferred claim is not
    pending; LEAD's holds Open and Parked, words luria never knew; NOTE
    declares no `open` group, so it is not covered at all."""
    root = project(tmp_path, monkeypatch, "pending: open\n")
    filed(root)
    assert codes() == {"CLAIM-001", "LEAD-001", "LEAD-002"}


def test_the_words_are_read_per_scheme(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch, "pending: open\n")
    schemes = config.current().schemes
    assert adr_pending.undecided(schemes["CLAIM"]) == frozenset({"Proposed"})
    assert adr_pending.undecided(schemes["NOTE"]) == frozenset()


def test_a_group_no_scheme_declares_is_refused(tmp_path, monkeypatch):
    with pytest.raises(ValueError) as caught:
        project(tmp_path, monkeypatch, "pending: undecided\n")
        config.current()
    message = str(caught.value)
    assert message.startswith("luria.yaml: pending: ")
    assert "no scheme declares a group `undecided` on `status`" in message


def test_the_page_says_what_it_covers_in_the_records_words(
        tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, "pending: open\n")
    filed(root)
    page = reports.pending_decisions()
    assert "`Proposed` and `Deferred` both describe" not in page
    assert "CLAIM: `Proposed`" in page
    assert "LEAD: `Open`, `Parked`" in page
    assert "Not covered: NOTE" in page


def test_the_undeclared_page_says_it_selects_nothing(tmp_path, monkeypatch):
    """An empty report and a record with nothing pending would read alike,
    so the undeclared page says why it is empty (DP-015)."""
    root = project(tmp_path, monkeypatch)
    filed(root)
    page = reports.pending_decisions()
    assert "declares no `pending:` group" in page
    assert "selects nothing" in page
