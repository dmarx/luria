# tests/test_builtin_meanings.py
"""`builtin-meanings`: where a record still leans on a meaning luria supplies.

No status word has built-in meaning (ADR-167), but until the old keys are
removed, three readers fall back to one when the record declares nothing:

- the pending report reads `Proposed` and `Deferred` when `pending:` is
  unset;
- the successor rule reads a scheme's `retires_on` when the successor field
  states no status rule;
- a view's `docs(..., in_force=...)` reads the scheme's `active` word.

A fallback reads exactly like a declaration (DP-015), and each one goes away
when the keys do. So each is a row of `builtin-meanings`, naming
`luria upgrade declared-meanings`, which writes the declaration.

<!-- unresolved-ok-file: ADR-001 — fixture code -->
"""
from __future__ import annotations

from pathlib import Path

from _config import merged
from luria import builtin_meanings, config, lint

BASE = """
issue_url: https://example.test/issues/{n}
vocabularies:
  statuses:
    Active: in force
    Proposed: not yet
    Deferred: waiting
    Superseded: replaced
  notes:
    Read: read
    Skimmed: glanced at
    Superseded: replaced
schemes:
  ADR:
    dir: record/decisions.d
    output: docs/decisions
    successor: superseded_by
    retires_on: Superseded
    fields:
      status: {vocabulary: statuses}
    references:
      superseded_by: {scheme: ADR, many: true, required: false}
  NOTE:
    dir: record/notes.d
    output: docs/notes
    active: Read
    successor: superseded_by
    retires_on: Superseded
    fields:
      status: {vocabulary: notes}
    references:
      superseded_by: {scheme: NOTE, many: true, required: false}
views:
  boot:
    template: record/views.d/BOOT.md.j2
    output: BOOT.md
"""

TEMPLATE = """# Boot
{% for d in docs("ADR", in_force=True) %}- {{ d.code }}
{% endfor %}{% for n in docs('NOTE', in_force=False) %}- {{ n.code }}
{% endfor %}"""

DECLARED = """
pending: undecided
schemes:
  ADR:
    fields:
      status:
        groups:
          undecided: {tags: [Proposed, Deferred]}
    references:
      superseded_by: {required_when: {status: [Superseded]}}
  NOTE:
    references:
      superseded_by: {required_when: {status: [Superseded]}}
"""


def project(tmp_path: Path, monkeypatch, *extra, template=TEMPLATE) -> Path:
    (tmp_path / "luria.yaml").write_text(merged(BASE, *extra))
    view = tmp_path / "record/views.d/BOOT.md.j2"
    view.parent.mkdir(parents=True, exist_ok=True)
    view.write_text(template)
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    return tmp_path


def test_each_fallback_in_use_is_a_row(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    rows = builtin_meanings.rows()
    assert rows == [
        "luria.yaml: `pending:` is unset, so the pending report reads the "
        "built-in Proposed and Deferred (`luria upgrade declared-meanings` "
        "declares them)",
        "luria.yaml: schemes.ADR: `superseded_by` states no status rule, so "
        "`retires_on: Superseded` decides what retires a document (`luria "
        "upgrade declared-meanings` declares it)",
        "luria.yaml: schemes.NOTE: `superseded_by` states no status rule, so "
        "`retires_on: Superseded` decides what retires a document (`luria "
        "upgrade declared-meanings` declares it)",
        "record/views.d/BOOT.md.j2:2: `in_force=` reads ADR's `active` word "
        "(`luria upgrade declared-meanings` names a group instead)",
        "record/views.d/BOOT.md.j2:3: `in_force=` reads NOTE's `active` word "
        "(`luria upgrade declared-meanings` names a group instead)",
    ]


def test_a_declared_record_has_none(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch, DECLARED,
            template="{% for d in docs('ADR', group={'status': 'undecided'})"
                     " %}{{ d.code }}{% endfor %}\n")
    assert builtin_meanings.rows() == []


def test_it_is_a_lint_class(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    assert "builtin-meanings" in lint.FAILABLE
    sections = {name: rows for name, _, rows in lint.status_sections()}
    assert len(sections["builtin-meanings"]) == 5
