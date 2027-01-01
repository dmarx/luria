# tests/test_deprecation.py
"""A deprecated command still works, and says once per run what replaces it
(LU-ADR-171 point 3, roadmap #481)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from luria import deprecation  # noqa: E402


def test_a_deprecation_is_said_once_per_run(capsys):
    deprecation.reset()
    deprecation.warn("luria thing", "mantle's other thing")
    deprecation.warn("luria thing", "mantle's other thing")
    err = capsys.readouterr().err
    assert err.count("deprecated") == 1
    assert "luria thing" in err and "mantle's other thing" in err

