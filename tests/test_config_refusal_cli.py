# tests/test_config_refusal_cli.py
"""A config luria refuses is reported as its message, not as a traceback.

Every record crossing a version boundary meets a refusal first. Printed
under a Python stack, the sentence that says what to do is the last line
of thirty, and reads as a crash in luria rather than as an instruction.
"""
from __future__ import annotations

import subprocess
import sys


def luria(root, *args):
    return subprocess.run([sys.executable, "-m", "luria.cli", *args],
                          cwd=root, capture_output=True, text=True,
                          env={**__import__("os").environ,
                               "LURIA_ROOT": str(root)})


def test_a_refused_config_prints_its_message_and_fails(tmp_path):
    (tmp_path / "luria.yaml").write_text(
        "schemes:\n  ADR:\n    dir: record/decisions.d\n"
        "    output: docs/decisions\n    active: Active\n")
    done = luria(tmp_path, "lint")
    assert done.returncode == 2
    assert "Traceback" not in done.stderr
    assert done.stderr.startswith("luria: luria.yaml: ")
    assert "schemes.ADR.active" in done.stderr


def test_unreadable_yaml_is_a_refusal_too(tmp_path):
    (tmp_path / "luria.yaml").write_text("schemes: [unclosed\n")
    done = luria(tmp_path, "lint")
    assert done.returncode == 2
    assert "Traceback" not in done.stderr
    assert "luria.yaml: not valid YAML" in done.stderr


def test_a_refusal_is_still_a_value_error_to_callers():
    from luria.config import ConfigError
    assert issubclass(ConfigError, ValueError)
