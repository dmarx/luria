# tests/test_successor_rule.py
"""Which statuses retire a document is read from the successor field's own
`required_when` (ADR-167 point 7, phase 3 of #448).

A record already says which statuses demand a successor, on the field that
holds it: `superseded_by: {required_when: {status: [Superseded]}}`. The
scheme's `retires_on` said it a second time, as one word, and the two could
disagree. The declaration is read; `retires_on` is the fallback only where
the successor field declares no status rule, until the upgrade step writes
one.

<!-- unresolved-ok-file: LEAD-001, LEAD-002 — fixture codes -->
"""
from __future__ import annotations

from pathlib import Path

from _config import merged
from luria import config, relate, statuses

BASE = """
vocabularies:
  lead-statuses:
    Open: being followed
    Merged: folded into another lead
    Replaced: a better lead took its place
    Done: finished
schemes:
  LEAD:
    dir: record/leads.d
    output: docs/leads
    active: Open
    retires_on: Merged
    successor: superseded_by
    fields:
      status:
        vocabulary: lead-statuses
    references:
      superseded_by:
        scheme: LEAD
        many: true
        required: false
        required_when:
          status: [Replaced, Merged]
"""

UNRULED = """
vocabularies:
  lead-statuses:
    Open: being followed
    Merged: folded into another lead
    Done: finished
schemes:
  LEAD:
    dir: record/leads.d
    output: docs/leads
    active: Open
    retires_on: Merged
    successor: superseded_by
    fields:
      status:
        vocabulary: lead-statuses
    references:
      superseded_by: {scheme: LEAD, many: true, required: false}
"""


def project(tmp_path: Path, monkeypatch, text: str = BASE) -> Path:
    (tmp_path / "luria.yaml").write_text(merged(text))
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    return tmp_path


def lead(root: Path, n: int, status: str, extra: str = "") -> Path:
    code = f"LEAD-{n:03d}"
    path = root / "record/leads.d" / f"{code}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\nstatus: {status}\n{extra}title: 'Lead {n}'\n"
                    f"date: '2026-01-01'\n---\n\n# {code}: Lead {n}\n\n"
                    "Body.\n")
    return path


def scheme():
    return config.current().schemes["LEAD"]


def test_the_successor_fields_rule_names_the_retiring_statuses(
        tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    assert statuses.retiring(scheme()) == ("Replaced", "Merged")


def test_retires_on_is_the_fallback_where_the_field_has_no_rule(
        tmp_path, monkeypatch):
    project(tmp_path, monkeypatch, UNRULED)
    assert statuses.retiring(scheme()) == ("Merged",)


def test_relate_accepts_every_declared_retiring_status(tmp_path, monkeypatch):
    """`Replaced` is not `retires_on`, and the field's rule names it, so
    naming a successor on a Replaced lead is no surprise."""
    root = project(tmp_path, monkeypatch)
    lead(root, 1, "Replaced")
    lead(root, 2, "Open")
    done = relate.relate("LEAD-001", "superseded_by", "LEAD-002")
    assert not [n for n in done.notes if "status is" in n], done.notes


def test_relate_names_the_declared_words_when_the_status_is_none(
        tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    lead(root, 1, "Open")
    lead(root, 2, "Open")
    done = relate.relate("LEAD-001", "superseded_by", "LEAD-002")
    assert any("Replaced or Merged" in n for n in done.notes), done.notes


def test_repair_reads_a_successor_out_of_any_retiring_status(
        tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    text = ("---\nstatus: Replaced — by LEAD-002\ntitle: 'Lead 1'\n"
            "date: '2026-01-01'\n---\n\n# LEAD-001: Lead 1\n")
    fixed = statuses.repair(text, scheme())
    assert fixed is not None and "superseded_by:\n- LEAD-002" in fixed
