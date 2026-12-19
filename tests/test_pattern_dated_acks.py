# tests/test_pattern_dated_acks.py
"""`acknowledgement: dated` — a pattern whose matches only an expiring
acknowledgement answers for.

Some shapes are tolerable for a while and never for good: a document resting
on a retired premise is the case that motivated it (ADR-167). Whether a
check wants a date is the check's own property, so it is declared beside
the pattern: an undated `pattern-ok` answers for none of its matches, and is
reported stale saying so.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from _config import merged
from luria import config, pattern_report

BASE = """
issue_url: https://example.test/issues/{n}
schemes:
  CLAIM:
    dir: record/claims.d
    output: docs/claims
    references:
      rests_on: {scheme: CLAIM, many: true, required: false}
patterns:
  retired_premise:
    match: "(c:CLAIM)-[:rests_on]->(p:CLAIM {status: 'Superseded'})"
    report: true
    acknowledgement: dated
  draft_premise:
    match: "(c:CLAIM)-[:rests_on]->(p:CLAIM {status: 'Proposed'})"
    report: true
"""


def project(tmp_path: Path, monkeypatch, *extra) -> Path:
    (tmp_path / "luria.yaml").write_text(merged(BASE, *extra))
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    return tmp_path


def doc(root: Path, number: int, status: str, body: str = "",
        rests_on=()) -> Path:
    code = f"CLAIM-{number:03d}"
    front = ["---", f"status: {status}", f"title: 'Doc {number}'",
             "date: '2026-01-01'"]
    if rests_on:
        front += ["rests_on:"] + [f"- {c}" for c in rests_on]
    front += ["---", "", f"# {code}: Doc {number}", "", body or "Body."]
    path = root / "record" / "claims.d" / f"{code}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(front) + "\n")
    return path


def shaped(root: Path, ack: str) -> None:
    doc(root, 1, "Superseded")
    doc(root, 2, "Proposed")
    doc(root, 3, "Active", body=ack, rests_on=["CLAIM-001", "CLAIM-002"])


def test_a_dated_acknowledgement_answers(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    shaped(root, "<!-- pattern-ok: retired_premise, draft_premise "
                 "until 2099-01-01 — moving off it -->")
    found = pattern_report.findings()
    assert found.rows == {}
    assert found.acknowledged == 2
    assert found.stale == []


def test_an_undated_one_answers_for_no_dated_match(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    shaped(root, "<!-- pattern-ok: retired_premise, draft_premise "
                 "— moving off it -->")
    found = pattern_report.findings()
    # The undated pattern is still answered; the dated one is not.
    assert list(found.rows) == ["retired_premise"]
    assert found.acknowledged == 1
    [stale] = found.stale
    assert "retired_premise" in stale
    assert "until <date>" in stale
    assert "draft_premise" not in stale.split("—")[0].split("names")[-1]
    # Adding a date is a person's call, not a prune.
    assert found.idle == []


def test_the_default_takes_any_acknowledgement(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    shaped(root, "<!-- pattern-ok: draft_premise — deliberate -->")
    found = pattern_report.findings()
    assert list(found.rows) == ["retired_premise"]
    assert found.stale == []


@pytest.mark.parametrize("value, message", [
    ("forever", "`acknowledgement` is 'forever'"),
    ("true", "`acknowledgement` is True"),
])
def test_a_value_other_than_any_or_dated_is_refused(tmp_path, monkeypatch,
                                                    value, message):
    project(tmp_path, monkeypatch, f"""
patterns:
  retired_premise:
    acknowledgement: {value}
""")
    with pytest.raises(ValueError, match=message.replace("(", r"\(")):
        config.current()


def test_it_needs_a_report(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch, """
patterns:
  plain:
    match: "(c:CLAIM)-[:rests_on]->(p:CLAIM)"
    acknowledgement: dated
""")
    with pytest.raises(ValueError, match="no `report: true`"):
        config.current()
