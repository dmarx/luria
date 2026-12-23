# tests/test_publications.py
"""Publications: what is rendered, declared apart from what the record is.

<!-- unresolved-ok-block: CLAIM-001 — fixture codes, not this record's -->
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from _config import merged
from luria import adr_index, concretize, config, publications, view_pins
from luria.config import ConfigError


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


BASE = """
issue_url: https://example.test/issues/{n}
schemes:
  CLAIM:
    dir: record/claims.d
    output: docs/claims
"""

PUBS = """
publications:
- record/publications.d/*.yaml
"""

REPO = """
renders: [indexes, record]
views:
  boot:
    template: record/views.d/BOOT.md.j2
    output: BOOT.md
"""

SITE = """
out: build/site
views:
  page:
    template: record/views.d/PAGE.md.j2
    output: docs/page.md
"""

CLAIM_1 = """---
status: Active
title: 'Constraints bind conduct'
version: 1
date: '2026-01-01'
---

# CLAIM-001: Constraints bind conduct

Body.
"""


@pytest.fixture
def record(tmp_path, monkeypatch):
    write(tmp_path, "record/claims.d/CLAIM-001.md", CLAIM_1)
    write(tmp_path, "record/views.d/BOOT.md.j2", "boot {{ docs('CLAIM') | length }}\n")
    write(tmp_path, "record/views.d/PAGE.md.j2", "page\n")
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    yield tmp_path
    config.reset()


def configure(root: Path, *parts: str, files: dict[str, str] | None = None):
    write(root, "luria.yaml", merged(BASE, *parts))
    for name, text in (files or {}).items():
        write(root, f"record/publications.d/{name}.yaml", text)
    config.reset()
    return config.current()


# --- loading ----------------------------------------------------------------

def test_no_publications_key_is_one_implicit_publication(record):
    cfg = configure(record, """
views:
  boot:
    template: record/views.d/BOOT.md.j2
    output: BOOT.md
""")
    assert list(cfg.publications) == ["default"]
    pub = cfg.publications["default"]
    assert pub.committed and pub.renders == frozenset(publications.RENDERERS)
    assert cfg.renders == frozenset(publications.RENDERERS)
    assert list(cfg.views) == ["boot"]


def test_a_publication_file_declares_its_views_and_renderers(record):
    cfg = configure(record, PUBS, files={"repo": REPO, "site": SITE})
    assert sorted(cfg.publications) == ["repo", "site"]
    assert cfg.publications["repo"].renders == {"indexes", "record"}
    # The committed union: the build publication's views are not the lint's.
    assert list(cfg.views) == ["boot"]
    assert cfg.renders == {"indexes", "record"}
    assert cfg.publications["site"].out == record / "build/site"


def test_name_defaults_to_the_file_stem_and_may_be_given(record):
    cfg = configure(record, PUBS,
                    files={"repo": "name: agents\nrenders: [indexes]\n"})
    assert list(cfg.publications) == ["agents"]


def test_views_beside_publications_are_refused_naming_the_upgrade(record):
    with pytest.raises(ConfigError, match="luria upgrade publications"):
        configure(record, PUBS, """
views:
  boot:
    template: record/views.d/BOOT.md.j2
    output: BOOT.md
""", files={"repo": REPO})


@pytest.mark.parametrize("text, says", [
    ("renders: [indexes, sitemap]\n", "no renderer sitemap"),
    ("renders: [indexes]\nwhere: x\n", "unknown key"),
    ("{}\n", "renders nothing"),
])
def test_a_malformed_publication_is_refused(record, text, says):
    with pytest.raises(ConfigError, match=says):
        configure(record, PUBS, files={"repo": text})


def test_a_glob_matching_nothing_is_refused(record):
    with pytest.raises(ConfigError, match="matches no file"):
        configure(record, PUBS)


def test_two_committed_publications_may_not_share_a_view_name(record):
    with pytest.raises(ConfigError, match="`boot` is a view of both"):
        configure(record, PUBS, files={"a": REPO, "b": REPO.replace(
            "output: BOOT.md", "output: OTHER.md")})


def test_two_committed_publications_may_not_write_one_path(record):
    with pytest.raises(ConfigError, match="already"):
        configure(record, PUBS, files={"a": REPO, "b": REPO.replace(
            "boot:", "other:")})


def test_a_view_error_names_the_publication_file(record):
    with pytest.raises(ConfigError,
                       match=r"record/publications.d/repo.yaml: views.boot"):
        configure(record, PUBS, files={"repo": "views:\n  boot: {}\n"})


# --- what is generated --------------------------------------------------------

def test_only_the_renderers_a_committed_publication_runs_are_generated(record):
    cfg = configure(record, PUBS, files={"repo": "views:\n" + REPO.split(
        "views:\n", 1)[1]})
    index = record / "docs/claims/README.md"
    assert not cfg.is_generated(index)
    assert cfg.is_generated(record / "BOOT.md")
    out = adr_index.outputs()
    assert index not in out and cfg.record_doc not in out
    assert record / "BOOT.md" in out


def test_a_publication_with_indexes_renders_them(record):
    configure(record, PUBS, files={"repo": REPO})
    assert record / "docs/claims/README.md" in adr_index.outputs()


# --- running one ----------------------------------------------------------

def test_index_publication_renders_only_that_publication(record):
    configure(record, PUBS, files={"repo": REPO, "other": """
views:
  other:
    template: record/views.d/PAGE.md.j2
    output: OTHER.md
"""})
    adr_index.run(publication="other")
    assert (record / "OTHER.md").exists()
    assert not (record / "BOOT.md").exists()
    assert not (record / "docs/claims/README.md").exists()


def test_index_with_no_publication_renders_every_committed_one(record):
    configure(record, PUBS, files={"repo": REPO, "site": SITE})
    adr_index.run()
    assert (record / "BOOT.md").exists()
    assert not (record / "docs/page.md").exists()
    assert not (record / "build/site").exists()


def test_a_build_publication_writes_under_its_out_only(record):
    configure(record, PUBS, files={"repo": REPO, "site": SITE})
    adr_index.run(publication="site")
    assert (record / "build/site/docs/page.md").read_text().endswith("page\n")
    assert not (record / "docs/page.md").exists()
    assert not (record / "BOOT.md").exists()


def test_a_build_publication_has_nothing_to_check(record, capsys):
    configure(record, PUBS, files={"repo": REPO, "site": SITE})
    with pytest.raises(SystemExit):
        adr_index.run(check=True, publication="site")
    assert "not committed" in capsys.readouterr().err


def test_check_of_one_publication_ignores_the_others(record):
    configure(record, PUBS, files={"repo": REPO, "other": """
views:
  other:
    template: record/views.d/PAGE.md.j2
    output: OTHER.md
"""})
    adr_index.run(publication="other")
    adr_index.run(check=True, publication="other")      # current: no exit


def test_an_unknown_publication_is_refused_naming_the_known(record):
    configure(record, PUBS, files={"repo": REPO})
    with pytest.raises(SystemExit, match="publications: repo"):
        adr_index.run(publication="nope")


def test_selection_does_not_leak_past_the_block(record):
    cfg = configure(record, PUBS, files={"repo": REPO, "site": SITE})
    with publications.selected([cfg.publications["site"]]) as narrow:
        assert config.current() is narrow
        assert list(config.current().views) == ["page"]
    assert list(config.current().views) == ["boot"]


# --- pins -----------------------------------------------------------------

def test_a_publication_pins_into_its_own_lock(record):
    configure(record, PUBS, files={"repo": REPO.replace(
        "output: BOOT.md", "output: BOOT.md\n    pin: true")})
    view_pins.endorse("boot")
    lock = record / "record/publications.d/repo.lock.json"
    assert "boot" in json.loads(lock.read_text())
    assert not (record / "views.lock.json").exists()


# --- concretize -------------------------------------------------------------

def test_concretize_renders_no_view(record):
    configure(record, PUBS, files={"repo": REPO})
    write(record, "luria.yaml", merged(
        BASE, PUBS, {"schemes": {"CLAIM": {"allocate": "merge"}}}))
    write(record, "record/claims.d/CLAIM-tmpabcde.md",
          CLAIM_1.replace("CLAIM-001", "CLAIM-tmpabcde"))
    config.reset()
    concretize.run()
    assert (record / "record/claims.d/CLAIM-002.md").exists()
    assert not (record / "BOOT.md").exists()
    assert not (record / "docs/claims/README.md").exists()


# --- the upgrade ------------------------------------------------------------

UPGRADABLE = """issue_url: https://example.test/issues/{n}
schemes:
  CLAIM:
    dir: record/claims.d
    output: docs/claims
# The bootloader, rendered from a template.
views:
  boot:
    template: record/views.d/BOOT.md.j2
    output: BOOT.md
# Kept: it heads the next key.
stale_days: 30
"""


def test_upgrade_moves_the_views_into_a_publication(record):
    from luria import upgrade
    write(record, "luria.yaml", UPGRADABLE)
    upgrade.run("publications", root=str(record))
    text = (record / "luria.yaml").read_text()
    assert "views:" not in text and "publications:\n- record/" in text
    assert "# Kept: it heads the next key.\nstale_days: 30" in text
    moved = (record / "record/publications.d/default.yaml").read_text()
    assert moved.startswith("renders: [indexes,")
    assert "# The bootloader, rendered from a template.\nviews:\n  boot:" in moved
    config.reset()
    cfg = config.current()
    assert list(cfg.views) == ["boot"]
    assert cfg.renders == frozenset(publications.RENDERERS)


def test_upgrade_is_a_no_op_once_publications_are_declared(record, capsys):
    from luria import upgrade
    configure(record, PUBS, files={"repo": REPO})
    before = (record / "luria.yaml").read_text()
    upgrade.run("publications", root=str(record))
    assert (record / "luria.yaml").read_text() == before
    assert "nothing to move" in capsys.readouterr().out


def test_upgrade_dry_run_writes_nothing(record):
    from luria import upgrade
    write(record, "luria.yaml", UPGRADABLE)
    upgrade.run("publications", dry_run=True, root=str(record))
    assert (record / "luria.yaml").read_text() == UPGRADABLE
    assert not (record / "record/publications.d").exists()
