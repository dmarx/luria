"""Pending documents across every scheme (#230).

`adr_pending.pending()` deliberately spans every scheme — "a report that
covered one scheme would go quietly blind the day a project configured a
second". The page that groups them by scheme is the publication's since
3.0 (ADR-171); the badge reads `pending()`, never a rendered file, and
this pins that its count spans every scheme.
"""

from __future__ import annotations

import yaml

from _config import PENDING, merged, undecided_status

from pathlib import Path

import pytest

from luria import adr_pending, badges, config


# The fixture's schemes are deliberately RFC/SPEC/LIT rather than the one this
# record declares for itself. A suite that writes a real decision's code down
# as a specimen is read by the reference scanner as citing it (#231) — and the
# number this test first used names a Superseded decision, so it earned a
# retired-citation warning and would have wanted a fourth `unlinted-file:`
# beside the three that issue is already about. A prefix this record does not
# declare is invisible to the scanner and needs no directive.
#
# The first draft of this comment spelled that code out and re-earned the
# warning, which is the same lesson twice: the mitigation is not writing it.


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


STATUSES = ("Active:\n  blurb: in force\nProposed:\n  blurb: not yet\n"
            "Deferred:\n  blurb: parked\nSuperseded:\n  blurb: replaced\n"
            "Rejected:\n  blurb: declined\n")


def project(tmp_path, monkeypatch, schemes=("RFC", "SPEC")) -> Path:
    """A record with one or two schemes, declared in the order given."""
    tables = {"schemes": {p: {"dir": f"record/{p.lower()}.d"}
                          for p in schemes}}
    # One vocabulary, named by every scheme that uses it — which is what
    # replaced a statuses.yaml beside each scheme's records (ADR-098).
    tables["vocabularies"] = {"statuses": yaml.safe_load(STATUSES)}
    for p in schemes:
        tables["schemes"][p]["fields"] = {"status": undecided_status()}
    write(tmp_path, "luria.yaml", merged("""
issue_url: https://example.test/issues/{n}
""", PENDING, tables))
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    return tmp_path


def doc(root: Path, prefix: str, number: int, status: str = "Proposed",
        date: str = "2026-01-01") -> Path:
    return write(root, f"record/{prefix.lower()}.d/{prefix}-{number:03d}.md",
                 f"---\nstatus: {status}\ntitle: '{prefix} {number}'\n"
                 f"date: '{date}'\n---\n\n# {prefix}-{number:03d}: {prefix} {number}\n")


# --- the grouping ------------------------------------------------------------













# --- what must not move ------------------------------------------------------



def test_the_badge_count_is_unchanged_by_the_grouping(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    doc(root, "RFC", 1)
    doc(root, "SPEC", 1)
    assert badges.counts() == len(adr_pending.pending()) == 2

