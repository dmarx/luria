# tests/test_view_checks.py
"""`luria index --verify`: what only luria's rendered views can show.

Rendering and linting are independent (ADR-166). The lint reads
sources and renders nothing, and the verify renders luria's own views in
memory, writes nothing, and reports a hand-written file in a view directory
and a fragment link that reaches nothing. What mantle's publication writes
is mantle's to check (ADR-171).

<!-- unresolved-ok-block: CLAIM-002 — a fixture code, not this record's -->
"""
from __future__ import annotations

import pytest

from _config import merged
from _record import BASE, CLAIM_1, CLAIM_2, write
from luria import adr_index, config


def _record(root, monkeypatch):
    write(root, "luria.yaml", merged(BASE))
    write(root, "record/claims.d/CLAIM-001.md", CLAIM_1)
    write(root, "record/claims.d/CLAIM-002.md", CLAIM_2)
    monkeypatch.setenv("LURIA_ROOT", str(root))
    config.reset()


@pytest.fixture(autouse=True)
def _reset():
    yield
    config.reset()


def test_verify_writes_nothing(tmp_path, monkeypatch, capsys):
    _record(tmp_path, monkeypatch)
    adr_index.run(verify=True)
    assert "render clean" in capsys.readouterr().out
    assert not (tmp_path / "docs" / "record.md").exists()


def test_verify_fails_a_hand_written_file_in_a_view_directory(
        tmp_path, monkeypatch, capsys):
    _record(tmp_path, monkeypatch)
    write(tmp_path, "docs/reports/notes.md", "# Notes\n\nWritten by hand.\n")
    with pytest.raises(SystemExit):
        adr_index.run(verify=True)
    assert "docs/reports/notes.md: not something the generator wrote" in \
        capsys.readouterr().err


def test_verify_fails_a_fragment_link_that_reaches_nothing(
        tmp_path, monkeypatch, capsys):
    _record(tmp_path, monkeypatch)
    write(tmp_path, "docs/guide.md",
          "# Guide\n\nSee [the inference](../record/claims.d/CLAIM-001.md#nowhere).\n")
    with pytest.raises(SystemExit):
        adr_index.run(verify=True)
    assert "`#nowhere`" in capsys.readouterr().err
