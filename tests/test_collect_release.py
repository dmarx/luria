# tests/test_collect_release.py
"""A release is a collection point (#464).

Collected on a weekly cadence alone, a changelog had no section for a version
cut between two collections, and the release notes were the pull-request
list, naming nothing that breaks. So collection takes a version: the batch is
headed by it, holds only the fragments present at the release's tag, and
puts every fragment's `### Breaking` section first, where a reader moving a
record across the release looks. `luria release-notes` reads that section
back out of the changelog — one source for both — with links a release page
can follow.
"""
from __future__ import annotations

import subprocess

import pytest

from luria import config
from luria.collect import collect
from luria.release_notes import absolutize, section, splice

VIEW = """# Changelog

<!-- luria-insert-here -->

## 2026-07-01

- an old batch
"""


def test_a_version_heads_the_batch_with_the_date():
    out = collect(VIEW, ["- a change"], style="changelog",
                  date="2026-08-04", version="2.3.0")
    assert "## 2.3.0 — 2026-08-04\n\n- a change" in out
    assert out.index("## 2.3.0") < out.index("## 2026-07-01")


def test_a_release_with_only_stubs_still_gets_its_section():
    """A version heading says the release happened; with nothing under it
    the changelog would skip a version silently (DP-015)."""
    out = collect(VIEW, ["<!-- nothing user-facing -->"], style="changelog",
                  date="2026-08-04", version="2.3.0")
    assert "## 2.3.0 — 2026-08-04\n\nNo user-facing changes." in out


def test_breaking_sections_lead_the_batch_newest_first():
    older = ("### Breaking\n\n- `x` is refused; run `luria upgrade x`.\n\n"
             "### Added\n\n- a thing")
    newer = "### Fixed\n\n- a bug\n\n### Breaking\n\n- `y` is gone."
    out = collect(VIEW, [older, newer], style="changelog",
                  date="2026-08-04", version="2.3.0")
    batch = out.split("## 2.3.0 — 2026-08-04\n\n", 1)[1].split("## 2026", 1)[0]
    assert batch.startswith(
        "### Breaking\n\n- `y` is gone.\n\n- `x` is refused; run "
        "`luria upgrade x`.\n\n")
    assert batch.count("### Breaking") == 1
    assert batch.index("### Fixed") < batch.index("### Added")


def test_a_fragment_that_is_only_breaking_leaves_no_empty_entry():
    out = collect(VIEW, ["### Breaking\n\n- `y` is gone.", "- other"],
                  style="changelog", date="2026-08-04")
    batch = out.split("## 2026-08-04\n\n", 1)[1].split("## 2026-07", 1)[0]
    assert batch == "### Breaking\n\n- `y` is gone.\n\n- other\n\n"


def test_section_reads_one_version_back():
    text = collect(VIEW, ["- a change"], style="changelog",
                   date="2026-08-04", version="2.3.0")
    assert section(text, "2.3.0") == "- a change"
    assert section(text, "2.3") is None


def test_relative_links_resolve_against_the_release_tree():
    text = ("See [ADR-1](record/decisions.d/ADR-1.md), [the how-to]"
            "(docs/how-to/x.md#step-2), [ext](https://e.test/a), and "
            "[here](#anchor).")
    out = absolutize(text, "https://github.com/o/r/blob/2.3.0/")
    assert "(https://github.com/o/r/blob/2.3.0/record/decisions.d/ADR-1.md)" in out
    assert "(https://github.com/o/r/blob/2.3.0/docs/how-to/x.md#step-2)" in out
    assert "(https://e.test/a)" in out and "(#anchor)" in out


def test_a_changelog_below_the_root_resolves_from_its_own_directory():
    out = absolutize("[a](../docs/x.md)", "https://h.test/blob/v1/",
                     frame="notes")
    assert out == "[a](https://h.test/blob/v1/docs/x.md)"


def test_splice_prepends_once_and_replaces_on_a_rerun():
    first = splice("## What's Changed\n* #1", "notes one")
    assert first.endswith("## What's Changed\n* #1")
    again = splice(first, "notes two")
    assert "notes two" in again and "notes one" not in again
    assert again.count("## What's Changed") == 1


# ── over a repository ──────────────────────────────────────────────────────

def git(root, *args):
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path, monkeypatch):
    (tmp_path / "luria.yaml").write_text(
        "issue_url: https://example.test/issues/{n}\n"
        "fragments:\n  changelog.d: {file: CHANGELOG.md, style: changelog}\n")
    (tmp_path / "CHANGELOG.md").write_text(VIEW)
    (tmp_path / "changelog.d").mkdir()
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    git(tmp_path, "init", "-q")
    commit(tmp_path, "root")
    return tmp_path


def commit(root, message="c"):
    git(root, "add", "-A")
    git(root, "-c", "user.name=t", "-c", "user.email=t@t.test",
        "commit", "-q", "-m", message)


def changelog_dir(root) -> str:
    return "changelog.d"


def test_at_collects_only_what_the_tag_holds(repo):
    from luria import collect as collector
    name = changelog_dir(repo)
    (repo / name).mkdir(parents=True, exist_ok=True)
    (repo / name / "a.md").write_text("- in the release\n")
    commit(repo)
    git(repo, "tag", "2.3.0")
    (repo / name / "b.md").write_text("- merged after the tag\n")
    commit(repo)
    collector.run(dir=name, version="2.3.0", at="2.3.0", date="2026-12-19")
    cfg = config.current()
    text = (repo / cfg.fragments[name].target).read_text()
    assert section(text, "2.3.0") == "- in the release"
    assert "## 2.3.0 — 2026-12-19" in text
    assert (repo / name / "b.md").exists()
    assert not (repo / name / "a.md").exists()


def test_a_version_already_collected_is_not_collected_twice(repo, capsys):
    from luria import collect as collector
    name = changelog_dir(repo)
    (repo / name).mkdir(parents=True, exist_ok=True)
    (repo / name / "a.md").write_text("- once\n")
    commit(repo)
    collector.run(dir=name, version="2.3.0")
    (repo / name / "late.md").write_text("- late\n")
    collector.run(dir=name, version="2.3.0")
    text = (repo / config.current().fragments[name].target).read_text()
    assert text.count("## 2.3.0") == 1
    assert (repo / name / "late.md").exists()
    assert "already has a 2.3.0 section" in capsys.readouterr().out


def test_release_notes_refuse_a_version_with_no_section(repo):
    from luria import release_notes
    with pytest.raises(SystemExit, match="no 9.9.9 section"):
        release_notes.run("9.9.9")


def test_release_notes_print_the_section_with_absolute_links(repo, capsys):
    from luria import collect as collector, release_notes
    name = changelog_dir(repo)
    (repo / name).mkdir(parents=True, exist_ok=True)
    (repo / name / "a.md").write_text(
        "### Breaking\n\n- see [the how-to](docs/how-to/x.md)\n")
    commit(repo)
    collector.run(dir=name, version="2.3.0")
    capsys.readouterr()
    release_notes.run("2.3.0", link_base="https://h.test/o/r/blob/2.3.0/")
    out = capsys.readouterr().out
    assert "### Breaking" in out
    assert "(https://h.test/o/r/blob/2.3.0/docs/how-to/x.md)" in out


@pytest.mark.parametrize("command", ["collect", "release-notes"])
def test_a_version_read_as_a_number_is_refused(repo, command):
    """Fire reads `--version 2.30` as 2.3; filed under that, the section
    would name another release."""
    from luria import collect as collector, release_notes
    run = collector.run if command == "collect" else release_notes.run
    with pytest.raises(SystemExit, match="read as the number 2.3"):
        run(version=2.3)
