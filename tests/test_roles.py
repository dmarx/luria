# tests/test_roles.py
"""`roles:` names the files that play a part by where they live, and the
`citations` facts say what every scanned file cites (ADR-167, phase
2 of #448).

A brief, a skill or a view template is not a document: it has no code and
no frontmatter. What it cites still matters, and which files are working
documents is a fact about their paths that the record states once.

<!-- unresolved-ok-file: CLAIM-001, CLAIM-002, CLAIM-009 — fixture codes -->
"""
from __future__ import annotations

from pathlib import Path

import pytest

from _config import merged
from luria import config, facts, ref_status

BASE = """
schemes:
  CLAIM:
    dir: record/claims.d
roles:
  code: {paths: ["src/**/*.py"], checks: code}
"""

ROLES = """
roles:
  working: [".claude/briefs/**/*.md"]
"""


def project(tmp_path: Path, monkeypatch, *extra, bindings: bool = True) -> Path:
    (tmp_path / "luria.yaml").write_text(merged(BASE, *extra, bindings=bindings))
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    ref_status.forget_scan()
    return tmp_path


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def claim(root: Path, n: int, status: str, body: str = "Body.") -> Path:
    code = f"CLAIM-{n:03d}"
    return write(root, f"record/claims.d/{code}.md",
                 f"---\nstatus: {status}\ntitle: 'Claim {n}'\n"
                 f"date: '2026-01-01'\n---\n\n# {code}: Claim {n}\n\n{body}\n")


def cites(root: Path) -> set[tuple]:
    found = facts.facts(families=("citations",))
    return {f.args for f in found if f.predicate == "cites"}


def roles(root: Path) -> set[tuple]:
    found = facts.facts(families=("citations",))
    return {f.args for f in found if f.predicate == "role"}


# --- config -----------------------------------------------------------------

def test_a_role_is_a_list_of_globs_or_a_table(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch, """
roles:
  working: [".claude/briefs/*.md"]
  views:
    paths: ["record/views.d/*.j2"]
    blurb: Templates a reader acts on.
""")
    found = config.current().roles
    assert found["working"].paths == (".claude/briefs/*.md",)
    assert found["views"].blurb == "Templates a reader acts on."


def test_no_roles_is_the_default(tmp_path, monkeypatch):
    (tmp_path / "luria.yaml").write_text(
        merged({"schemes": {"CLAIM": {"dir": "record/claims.d"}}},
               bindings=False))
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    assert config.current().roles == {}


@pytest.mark.parametrize("spec, says", [
    ("roles:\n  working-document: ['a/*.md']\n",
     "letters, digits and underscores"),
    ("roles:\n  CLAIM: ['a/*.md']\n", "is also a scheme"),
    ("roles:\n  working: []\n", "names no paths"),
    ("roles:\n  working: {paths: ['a'], glob: 'b'}\n", "glob is not a key"),
])
def test_a_role_that_could_not_mean_one_thing_is_refused(
        tmp_path, monkeypatch, spec, says):
    with pytest.raises(ValueError) as caught:
        project(tmp_path, monkeypatch, spec)
        config.current()
    assert says in str(caught.value)


def test_a_role_file_is_scanned_even_outside_the_code_globs(
        tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, ROLES)
    brief = write(root, ".claude/briefs/one.md", "See CLAIM-001.\n")
    assert brief in ref_status.scanned_files()


# --- facts ------------------------------------------------------------------

def test_a_document_cites_by_its_code_and_a_file_by_its_path(
        tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, ROLES)
    claim(root, 1, "Active")
    claim(root, 2, "Proposed", body="Rests on CLAIM-001.")
    write(root, "src/mod.py", "# per CLAIM-002\n")
    write(root, ".claude/briefs/one.md", "Follow CLAIM-001 and CLAIM-002.\n")
    assert cites(root) == {
        ("CLAIM-002", "CLAIM-001"),
        ("src/mod.py", "CLAIM-002"),
        (".claude/briefs/one.md", "CLAIM-001"),
        (".claude/briefs/one.md", "CLAIM-002"),
    }


def test_a_code_naming_no_document_is_no_edge(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    claim(root, 1, "Active", body="Compare CLAIM-009.")
    assert cites(root) == set()


def test_a_citation_is_one_edge_however_often_it_is_written(
        tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    claim(root, 1, "Active")
    write(root, "src/mod.py", "# CLAIM-001\n# again CLAIM-001\n")
    assert cites(root) == {("src/mod.py", "CLAIM-001")}


def test_each_file_a_role_names_has_the_role(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, ROLES)
    write(root, ".claude/briefs/one.md", "Nothing cited.\n")
    write(root, ".claude/briefs/deep/two.md", "Nothing either.\n")
    write(root, ".claude/other.md", "Not a brief.\n")
    assert {r for r in roles(root) if r[1] == "working"} == {
        (".claude/briefs/one.md", "working"),
        (".claude/briefs/deep/two.md", "working")}


# --- a role over what the scan reads ------------------------------------------

def test_a_scanned_role_names_every_file_the_reference_scan_reads(
        tmp_path, monkeypatch):
    """`scanned: true` is the scan's own file set, not a copy of its globs:
    a copy would drift from `docs`, `code` and `historical` (DP-003)."""
    root = project(tmp_path, monkeypatch, ROLES,
                   {"roles": {"current": {"scanned": True}}})
    claim(root, 1, "Active")
    write(root, "src/a.py", "# cites CLAIM-001\n")
    write(root, ".claude/briefs/b.md", "CLAIM-001\n")
    write(root, "CHANGELOG.md", "CLAIM-001\n")
    got = config.current().role_files()["current"]
    assert got == ref_status.scanned_files()
    rels = {p.relative_to(root).as_posix() for p in got}
    assert {"src/a.py", ".claude/briefs/b.md",
            "record/claims.d/CLAIM-001.md"} <= rels
    assert "CHANGELOG.md" not in rels


def test_a_document_in_a_scanned_role_is_its_code(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch,
                   {"roles": {"current": {"scanned": True}}})
    claim(root, 1, "Active")
    roles = {f.args for f in facts.facts(families=("citations",))
             if f.predicate == "role"}
    assert ("CLAIM-001", "current") in roles


@pytest.mark.parametrize("spec, says", [
    ({"scanned": True, "paths": ["a/*.md"]}, "beside"),
    ({"scanned": "yes"}, "true or false"),
    ({"scanned": False}, "names no paths"),
])
def test_a_scanned_role_is_refused_when_it_cannot_mean_one_thing(
        tmp_path, monkeypatch, spec, says):
    project(tmp_path, monkeypatch, {"roles": {"current": spec}})
    with pytest.raises(ValueError, match=says):
        config.current()


def test_a_mention_is_not_a_cites_edge(tmp_path, monkeypatch):
    """`mention-ok` says the code is named, not cited, so a pattern over
    `-[:CITES]->` does not see it — as the citation check never did."""
    root = project(tmp_path, monkeypatch, ROLES)
    claim(root, 1, "Superseded")
    claim(root, 2, "Active")
    write(root, ".claude/briefs/b.md",
          "<!-- mention-ok: CLAIM-001 — the term's history -->\n"
          "CLAIM-001 is named here; CLAIM-002 is cited.\n")
    got = {c for w, c in cites(root) if w == ".claude/briefs/b.md"}
    assert got == {"CLAIM-002"}
