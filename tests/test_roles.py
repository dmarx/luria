# tests/test_roles.py
"""`roles:` names the files that play a part by where they live, and the
`citations` facts say what every scanned file cites (ADR-tmp2q8cm, phase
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
code:
  globs: ["src/**/*.py"]
schemes:
  CLAIM:
    dir: record/claims.d
    output: docs/claims
"""

ROLES = """
roles:
  working: [".claude/briefs/**/*.md"]
"""


def project(tmp_path: Path, monkeypatch, *extra) -> Path:
    (tmp_path / "luria.yaml").write_text(merged(BASE, *extra))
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
    project(tmp_path, monkeypatch)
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
    assert roles(root) == {(".claude/briefs/one.md", "working"),
                           (".claude/briefs/deep/two.md", "working")}
