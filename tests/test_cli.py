"""The entry point under Fire (ADR-039): typed functions, derived help,
exit codes by SystemExit only.

The dispatch itself is exercised end-to-end by every other test file and by
the smoke run in publish.yml; what needs its own tests is the surface — the
commands are registered, an unknown name refuses with the list, and a
failing gate's exit code survives Fire.
"""

from __future__ import annotations

import subprocess
import sys

from luria import (ack, cli, collect, concretize, export, facts,
                   init, link_refs, lint, mcp, migrate, new, relate, release_notes,
                   remotes, repair, upgrade, unconcretize)


def test_every_command_is_registered():
    assert cli.COMMANDS == {
        "lint": lint.run, "link": link_refs.run, "repair": repair.run,
        "ack": ack.run,
        "new": new.run, "relate": relate.run, "concretize": concretize.run,
        "migrate": migrate.run, "remotes": remotes.run,
        "export": export.run, "facts": facts.run,
        "init": init.run,
        "collect": collect.run, "config": init.config_run,
        "upgrade": upgrade.run, "mcp": mcp.run,
        "unconcretize": unconcretize.run,
        "release-notes": release_notes.run,
    }


def _luria(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", "luria.cli", *args],
                          capture_output=True, text=True)


def test_an_unknown_command_refuses_with_the_list():
    proc = _luria("frobnicate")
    assert proc.returncode == 2
    assert "Cannot find key" in proc.stderr
    for name in cli.COMMANDS:
        assert name in proc.stderr, "the refusal names what does exist"


def test_a_retired_command_says_what_replaced_it():
    """`luria index` writes nothing since every page is mantle's
    (ADR-181). A CI step that still runs it fails, and says why:
    Fire's own refusal would only list the commands that exist."""
    proc = _luria("index", "--verify")
    assert proc.returncode == 2
    assert "luria index: retired" in proc.stderr
    assert "luria lint" in proc.stderr and "views.yaml" in proc.stderr
    assert "index" not in cli.COMMANDS


def test_help_derives_from_the_functions():
    proc = _luria("--", "--help")
    out = proc.stdout + proc.stderr
    for name in cli.COMMANDS:
        assert name in out


def test_a_failing_gate_exits_nonzero(tmp_path, monkeypatch):
    """`luria lint` as a CI gate: SystemExit must survive Fire — Fire prints
    return values, so an exit code can never be a return value."""
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    (tmp_path / "luria.yaml").write_text("""
                                         issue_url: ''
                                         """)
    adrs = tmp_path / "record" / "decisions.d"
    adrs.mkdir(parents=True)
    (adrs / "ADR-001.md").write_text(
        "---\nstatus: Bogus\ntitle: A decision\n---\n\n# ADR-001: A decision\n")
    proc = subprocess.run([sys.executable, "-m", "luria.cli", "lint"],
                          capture_output=True, text=True,
                          env={**__import__("os").environ,
                               "LURIA_ROOT": str(tmp_path)})
    assert proc.returncode == 1
    assert "Bogus" in proc.stderr
