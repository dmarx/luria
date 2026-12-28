# tests/test_check_bundles_config.py
"""`checks:` names bundles of text checks and roles name the bundles their
files get, so which files get which checks is the record's config
(ADR-tmpuydai). This file covers what the loader accepts and refuses; what a
check then reads is `test_check_bundles_files.py`.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from _config import merged
from luria import config

BASE = """
schemes:
  ADR:
    dir: record/decisions.d
"""

BUNDLES = """
checks:
  cited: [unresolved-codes, foreign-temp-codes]
  prose: [cited, broken-targets, wikilinks]
roles:
  sources: {sources: true, paths: [README.md], checks: prose}
  code: {paths: ["src/*.py"], checks: [cited]}
"""


def load(tmp_path: Path, monkeypatch, *extra) -> config.Config:
    (tmp_path / "luria.yaml").write_text(merged(BASE, *extra, bindings=False))
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    return config.current()


def refused(tmp_path, monkeypatch, *extra) -> str:
    with pytest.raises(ValueError) as caught:
        load(tmp_path, monkeypatch, *extra)
    return str(caught.value)


def test_a_bundle_resolves_to_the_checks_it_and_its_bundles_name(
        tmp_path, monkeypatch):
    cfg = load(tmp_path, monkeypatch, BUNDLES)
    assert cfg.bundle_checks("cited") == frozenset(
        {"unresolved-codes", "foreign-temp-codes"})
    assert cfg.bundle_checks("prose") == frozenset(
        {"unresolved-codes", "foreign-temp-codes", "broken-targets",
         "wikilinks"})


def test_a_role_names_its_bundles_as_one_name_or_a_list(tmp_path, monkeypatch):
    cfg = load(tmp_path, monkeypatch, BUNDLES)
    assert cfg.roles["sources"].checks == ("prose",)
    assert cfg.roles["sources"].sources is True
    assert cfg.roles["sources"].paths == ("README.md",)
    assert cfg.roles["code"].checks == ("cited",)
    assert cfg.role_checks("code") == frozenset(
        {"unresolved-codes", "foreign-temp-codes"})


def test_no_checks_table_binds_nothing(tmp_path, monkeypatch):
    cfg = load(tmp_path, monkeypatch)
    assert cfg.bundles == {}
    assert cfg.bound_checks() == frozenset()


def test_a_sources_role_needs_no_paths(tmp_path, monkeypatch):
    cfg = load(tmp_path, monkeypatch, """
checks:
  links: [broken-targets]
roles:
  sources: {sources: true, checks: links}
""")
    assert cfg.roles["sources"].paths == ()


def test_an_unknown_check_is_refused_with_the_known_ones(tmp_path, monkeypatch):
    msg = refused(tmp_path, monkeypatch, """
checks:
  prose: [broken-targetz]
roles:
  sources: {sources: true, checks: prose}
""")
    assert "checks.prose" in msg and "broken-targetz" in msg
    assert "broken-targets" in msg            # the known names are listed


def test_a_bundle_naming_itself_through_another_is_refused(tmp_path, monkeypatch):
    msg = refused(tmp_path, monkeypatch, """
checks:
  a: [b]
  b: [a]
roles:
  sources: {sources: true, checks: a}
""")
    assert "cycle" in msg and "a" in msg and "b" in msg


def test_an_empty_bundle_is_refused(tmp_path, monkeypatch):
    msg = refused(tmp_path, monkeypatch, """
checks:
  prose: []
roles:
  sources: {sources: true, checks: prose}
""")
    assert "checks.prose" in msg and "no check" in msg


def test_a_bundle_no_role_names_is_refused(tmp_path, monkeypatch):
    msg = refused(tmp_path, monkeypatch, """
checks:
  prose: [broken-targets]
  spare: [wikilinks]
roles:
  sources: {sources: true, checks: prose}
""")
    assert "checks.spare" in msg and "no role" in msg


def test_a_bundle_only_another_bundle_names_is_used(tmp_path, monkeypatch):
    cfg = load(tmp_path, monkeypatch, BUNDLES)
    assert "cited" in cfg.bundles             # named by `prose` and by `code`


def test_a_role_naming_an_unknown_bundle_is_refused(tmp_path, monkeypatch):
    msg = refused(tmp_path, monkeypatch, """
checks:
  prose: [broken-targets]
roles:
  sources: {sources: true, checks: [prose, links]}
""")
    assert "roles.sources" in msg and "links" in msg


def test_a_role_names_bundles_not_checks(tmp_path, monkeypatch):
    msg = refused(tmp_path, monkeypatch, """
checks:
  prose: [broken-targets]
roles:
  sources: {sources: true, checks: broken-targets}
""")
    assert "bundle" in msg and "broken-targets" in msg


def test_a_scanned_role_may_not_name_checks(tmp_path, monkeypatch):
    msg = refused(tmp_path, monkeypatch, """
checks:
  prose: [broken-targets]
roles:
  sources: {sources: true, checks: prose}
  scanned: {scanned: true, checks: prose}
""")
    assert "roles.scanned" in msg and "scanned" in msg


def test_a_bundle_named_like_a_check_is_refused(tmp_path, monkeypatch):
    msg = refused(tmp_path, monkeypatch, """
checks:
  wikilinks: [broken-targets]
roles:
  sources: {sources: true, checks: wikilinks}
""")
    assert "checks.wikilinks" in msg and "check" in msg


def test_code_globs_is_refused_naming_the_upgrade(tmp_path, monkeypatch):
    msg = refused(tmp_path, monkeypatch, """
code:
  globs: ["src/*.py"]
""")
    assert "code.globs" in msg and "luria upgrade check-bundles" in msg


def test_an_empty_code_globs_is_refused_too(tmp_path, monkeypatch):
    msg = refused(tmp_path, monkeypatch, """
code:
  globs: []
""")
    assert "code.globs" in msg
