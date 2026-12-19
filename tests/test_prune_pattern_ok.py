# tests/test_prune_pattern_ok.py
"""`luria repair --prune_stale` removes the `pattern-ok` that answer for nothing.

Narrowing a declared check is how a record says a citation was never a
problem: once a gate stops reporting pending documents, every acknowledgement
written for one answers for no match. A record that narrows its check across
thousands of documents should not have to delete those by hand, any more than
the `unresolved-ok` the same flag already removes (ADR-138, ADR-167).

The same bargain holds: removal changes no finding, and the repair checks
that rather than trusting it.

<!-- unresolved-ok-file: CLAIM-001, CLAIM-002, CLAIM-003 — fixture codes -->
"""
from __future__ import annotations

from pathlib import Path

from _config import merged
from luria import config, pattern_report, prune, ref_status

BASE = """
vocabularies:
  statuses:
    Active: in force
    Proposed: open
    Superseded: replaced
schemes:
  CLAIM:
    dir: record/claims.d
    output: docs/claims
    fields:
      status:
        vocabulary: statuses
        groups:
          retired: {tags: [Superseded]}
roles:
  working: ["notes/*.md"]
patterns:
  gate:
    match: (w:working)-[:CITES]->(r:CLAIM WHERE r.status IN retired)
    report: true
"""


def project(tmp_path: Path, monkeypatch) -> Path:
    (tmp_path / "luria.yaml").write_text(merged(BASE))
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    ref_status.forget_scan()
    return tmp_path


def claim(root: Path, n: int, status: str) -> None:
    path = root / "record" / "claims.d" / f"CLAIM-{n:03d}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\nstatus: {status}\ntitle: 'C{n}'\ntags:\n- x\n"
                    f"date: '2026-01-01'\n---\n\n# CLAIM-{n:03d}: C{n}\n")


def note(root: Path, body: str) -> Path:
    path = root / "notes" / "a.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body)
    ref_status.forget_scan()
    return path


def stale() -> list[str]:
    ref_status.forget_scan()
    return pattern_report.findings().stale


def test_a_directive_answering_for_no_match_is_deleted(tmp_path, monkeypatch):
    """The narrowing case: the code is Proposed, which the gate no longer
    reports, so the acknowledgement written for it answers for nothing."""
    root = project(tmp_path, monkeypatch)
    claim(root, 1, "Proposed")
    path = note(root, "# Notes\n\n<!-- pattern-ok: gate CLAIM-001 — was "
                      "retired -->\nSee CLAIM-001.\n")
    assert any("answers for no match" in s for s in stale())
    done = prune.prune_stale()
    assert [p for p, _, _ in done] == [path]
    assert path.read_text() == "# Notes\n\nSee CLAIM-001.\n"
    assert stale() == []


def test_an_idle_code_is_dropped_and_the_rest_kept(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    claim(root, 1, "Superseded")
    claim(root, 2, "Proposed")
    path = note(root, "<!-- pattern-ok: gate CLAIM-001, CLAIM-002 — history "
                      "-->\nSee CLAIM-001 and CLAIM-002.\n")
    assert any("names CLAIM-002, which is in no match" in s for s in stale())
    prune.prune_stale()
    assert path.read_text().startswith(
        "<!-- pattern-ok: gate CLAIM-001 — history -->")
    assert stale() == []
    ref_status.forget_scan()
    assert pattern_report.findings().rows == {}, "CLAIM-001 is still excused"


def test_a_directive_still_answering_is_left_alone(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    claim(root, 1, "Superseded")
    body = "<!-- pattern-ok: gate CLAIM-001 — history -->\nSee CLAIM-001.\n"
    path = note(root, body)
    assert prune.prune_stale() == []
    assert path.read_text() == body


def test_an_unknown_pattern_name_is_a_person_s_call(tmp_path, monkeypatch):
    """A name that is no pattern may be a typo of one that is: deleting it
    would surface the finding it was meant to answer, so it is left for the
    lint to report."""
    root = project(tmp_path, monkeypatch)
    claim(root, 1, "Superseded")
    body = "<!-- pattern-ok: gat CLAIM-001 — history -->\nSee CLAIM-001.\n"
    path = note(root, body)
    prune.prune_stale()
    assert path.read_text() == body


def test_a_code_in_the_middle_leaves_the_list_well_formed(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    claim(root, 1, "Superseded")
    claim(root, 2, "Proposed")
    claim(root, 3, "Superseded")
    path = note(root, "<!-- pattern-ok: gate CLAIM-001, CLAIM-002, CLAIM-003 "
                      "until 2099-01-01 — history -->\n"
                      "See CLAIM-001, CLAIM-002 and CLAIM-003.\n")
    prune.prune_stale()
    assert path.read_text().startswith(
        "<!-- pattern-ok: gate CLAIM-001, CLAIM-003 until 2099-01-01 — history -->")


def test_a_directive_whose_reason_cites_a_code_is_kept(tmp_path, monkeypatch):
    """Fired on this record: the only citation of a successor was in the
    stale directive's reason, so deleting the comment would have made the
    retired citation a finding again. The repair's own re-scan caught it."""
    root = project(tmp_path, monkeypatch)
    claim(root, 1, "Proposed")
    body = ("<!-- pattern-ok: gate CLAIM-001 — CLAIM-003 says why -->\n"
            "See CLAIM-001.\n")
    path = note(root, body)
    claim(root, 3, "Active")
    assert prune.prune_stale() == []
    assert path.read_text() == body
