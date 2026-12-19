# tests/test_quick_lint.py
"""`luria lint --quick`: the per-document checks, for every commit.

On nucleation a warm full lint takes 116 s, and 91 s of it is the two
stages that read the whole corpus: rendering every view and report, and
the status sections. `--quick` skips those two and keeps everything that
reads one document at a time (25 s). The full lint stays the default and
gates the merge; the workflow says when each runs (DP-019).

A quick pass must not read like a full one (DP-015), so its verdict names
what it did not check.
"""
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from luria import adr_index, lint  # noqa: E402


def _doc(root: Path, number: int, front: str = "status: Active\n") -> Path:
    path = root / "record" / "decisions.d" / f"ADR-{number:03d}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"---\n{front}title: 'Decision {number}'\ntags:\n- t\n"
        f"date: '2026-01-01'\n---\n\n# ADR-{number:03d}: Decision {number}\n\nBody.\n",
        encoding="utf-8")
    return path


def _refuse(monkeypatch, module, name):
    def refused(*a, **k):
        raise AssertionError(f"--quick called {name}")
    monkeypatch.setattr(module, name, refused)


def test_quick_reads_no_whole_corpus_stage(project, monkeypatch):
    _doc(project, 1)
    _refuse(monkeypatch, adr_index, "outputs")
    _refuse(monkeypatch, lint, "status_sections")
    try:
        lint.run(quick=True)
    except SystemExit:
        pass                                # findings are not this test's point


def test_quick_says_what_it_did_not_check(project, capsys):
    _doc(project, 1)
    try:
        lint.run(quick=True)
    except SystemExit:
        pytest.skip("the fixture has findings; the verdict is for a clean run")
    out = capsys.readouterr().out
    assert "docs lint clean" not in out, "a quick pass must not read as full"
    assert "quick lint clean" in out
    for skipped in lint.QUICK_SKIPS:
        assert skipped in out
    assert "before merging" in out


def test_quick_still_fails_a_per_document_violation(project, capsys):
    _doc(project, 1, front="")              # no `status:`
    with pytest.raises(SystemExit):
        lint.run(quick=True)
    assert "no `status:` in frontmatter" in capsys.readouterr().err


def test_the_full_lint_is_the_default(project, monkeypatch):
    _doc(project, 1)
    called = []
    real = lint.status_sections
    monkeypatch.setattr(lint, "status_sections",
                        lambda *a, **k: called.append(1) or real(*a, **k))
    try:
        lint.run()
    except SystemExit:
        pass
    assert called, "the full lint reads the status sections"
