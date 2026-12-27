# tests/test_check_bundles_upgrade.py
"""`luria upgrade check-bundles` (ADR-tmpuydai): the file sets luria read
until this release, written as roles and bundles, with `code.globs` gone."""

from pathlib import Path

import yaml

from luria import bundles_upgrade, config

OLD = """\
issue_url: https://example.test/issues/{n}
schemes:
  ADR:
    dir: record/decisions.d
code:
  globs:
  - src/*.py
  historical:
  - CHANGELOG.md
roles:
  working: [".claude/briefs/*.md"]
  scanned:
    scanned: true
"""


def _record(tmp_path: Path, monkeypatch, text: str = OLD) -> Path:
    (tmp_path / "luria.yaml").write_text(text)
    (tmp_path / "README.md").write_text("# Readme\n")
    wf = tmp_path / ".github" / "workflows" / "docs.yml"
    wf.parent.mkdir(parents=True)
    wf.write_text("name: Docs\n")
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    return tmp_path


def test_a_record_with_code_globs_is_pending(tmp_path, monkeypatch):
    root = _record(tmp_path, monkeypatch)
    assert bundles_upgrade.pending(root)


def test_the_upgrade_writes_what_luria_read(tmp_path, monkeypatch):
    root = _record(tmp_path, monkeypatch)
    bundles_upgrade.run(root)
    got = yaml.safe_load((root / "luria.yaml").read_text())
    assert "globs" not in got["code"]
    assert got["code"]["historical"] == ["CHANGELOG.md"]
    roles = got["roles"]
    assert list(roles)[:3] == ["sources", "code", "workflows"]
    assert roles["sources"] == {"sources": True, "paths": ["README.md"],
                                "checks": "prose"}
    assert roles["code"] == {"paths": ["src/*.py"], "checks": "code"}
    assert roles["workflows"]["checks"] == "workflow"
    assert roles["working"] == {"paths": [".claude/briefs/*.md"],
                                "checks": "cited"}
    assert "checks" not in roles["scanned"], "a scanned role names no checks"
    assert set(got["checks"]) == {"cited", "code", "prose", "workflow"}
    config.reset()
    cfg = config.current()           # and the result loads
    assert "bare-references" in cfg.role_checks("sources")
    assert "bare-references" not in cfg.role_checks("code")
    assert not bundles_upgrade.pending(root)


def test_a_dry_run_writes_nothing(tmp_path, monkeypatch):
    root = _record(tmp_path, monkeypatch)
    bundles_upgrade.run(root, dry_run=True)
    assert (root / "luria.yaml").read_text() == OLD


def test_a_name_the_record_already_uses_is_refused(tmp_path, monkeypatch):
    import pytest
    root = _record(tmp_path, monkeypatch,
                   OLD.replace("  working:", "  code:"))
    with pytest.raises(SystemExit):
        bundles_upgrade.run(root)
    assert "globs" in (root / "luria.yaml").read_text(), "nothing written"


def test_a_comment_in_the_config_survives(tmp_path, monkeypatch):
    root = _record(tmp_path, monkeypatch,
                   OLD.replace("  historical:", "  # dated records\n  historical:"))
    bundles_upgrade.run(root)
    assert "# dated records" in (root / "luria.yaml").read_text()
