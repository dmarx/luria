# tests/test_deprecation.py
"""A deprecated command still works, and says once per run what replaces it
(LU-ADR-171 point 3, roadmap #481)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from luria import deprecation, reports  # noqa: E402


def test_a_deprecation_is_said_once_per_run(capsys):
    deprecation.reset()
    deprecation.warn("luria thing", "mantle's other thing")
    deprecation.warn("luria thing", "mantle's other thing")
    err = capsys.readouterr().err
    assert err.count("deprecated") == 1
    assert "luria thing" in err and "mantle's other thing" in err


def test_luria_reports_still_writes_and_names_its_replacement(project, tmp_path, capsys):
    deprecation.reset()
    reports.run(out=str(tmp_path / "out"))
    captured = capsys.readouterr()
    assert "wrote" in captured.out
    assert "luria reports" in captured.err and "mantle" in captured.err
    assert any((tmp_path / "out").iterdir())
