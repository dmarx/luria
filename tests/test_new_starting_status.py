# tests/test_new_starting_status.py
"""The status `luria new` gives a document when its scheme has no template.

A new document is not yet decided. Where the record declares what that means
(`pending:`, a status group per scheme), the starting status is the first
word of the scheme's vocabulary in that group. Otherwise it is the old
reading: `Proposed` where the vocabulary has it, else the first word that is
not the scheme's `active` one, until the old keys go (ADR-167).
"""
from __future__ import annotations

from pathlib import Path

from _config import merged
from luria import config, new

BASE = """
vocabularies:
  asks:
    Open: being asked
    Answered: settled
    Waiting: set aside
    Proposed: drafted
schemes:
  Q:
    dir: record/q.d
    output: docs/q
    active: Open
    fields:
      status: {vocabulary: asks}
"""

PENDING = """
pending: undecided
schemes:
  Q:
    fields:
      status:
        groups:
          undecided: {tags: [Waiting, Proposed]}
"""


def status_of(tmp_path: Path, monkeypatch, *extra) -> str:
    (tmp_path / "luria.yaml").write_text(merged(BASE, *extra))
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    text = new.fallback(config.current().schemes["Q"], "Q-001",
                        "2026-01-01", "A title")
    return next(line.split(": ", 1)[1] for line in text.splitlines()
                if line.startswith("status: "))


def test_a_declared_pending_group_names_it(tmp_path, monkeypatch):
    # The vocabulary's order decides between the group's words.
    assert status_of(tmp_path, monkeypatch, PENDING) == "Waiting"


def test_without_a_declaration_the_old_reading_holds(tmp_path, monkeypatch):
    assert status_of(tmp_path, monkeypatch) == "Proposed"


def test_a_scheme_with_no_group_keeps_the_old_reading(tmp_path, monkeypatch):
    assert status_of(tmp_path, monkeypatch, """
pending: undecided
schemes:
  Q:
    fields:
      status:
        groups:
          other: {tags: [Waiting]}
  R:
    dir: record/r.d
    output: docs/r
    fields:
      status:
        groups:
          undecided: {tags: [Proposed]}
""") == "Proposed"
