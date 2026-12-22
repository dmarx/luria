"""`body` is a document's prose, the text beneath its frontmatter (ADR-117 gave
it that meaning for `luria new --body`). A field can't take the name: a scheme
declaring one is refused, and a document writing `body:` is a lint violation,
so the export never carries two things called body."""
from pathlib import Path

import pytest

from luria import config, lint

BASE = """
issue_url: https://example.test/issues/{n}
vocabularies:
  statuses:
    Active: {}
schemes:
  NOTE:
    dir: record/notes.d
    output: docs/notes
    render: index
    fields:
      status: {vocabulary: statuses}
"""


def test_a_scheme_declaring_a_body_field_is_refused(tmp_path):
    with pytest.raises(ValueError, match=r"schemes\.NOTE\.fields\.body: `body` is the document's prose"):
        config.load(tmp_path, text=BASE + "      body: {required: true}\n")


def test_a_scheme_declaring_a_body_reference_is_refused(tmp_path):
    text = BASE + "    references:\n      body: {scheme: NOTE}\n"
    with pytest.raises(ValueError, match=r"schemes\.NOTE\.references\.body: `body` is the document's prose"):
        config.load(tmp_path, text=text)


def _doc(root: Path, front: str) -> None:
    path = root / "record" / "decisions.d" / "ADR-001.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\nstatus: Active\n{front}title: 'Decision 1'\ntags:\n- t\n"
                    f"date: '2026-01-01'\n---\n\n# ADR-001: Decision 1\n\nBody.\n", encoding="utf-8")


def test_a_document_writing_body_in_its_frontmatter_is_a_violation(project, capsys):
    _doc(project, "body: a second body\n")
    with pytest.raises(SystemExit):
        lint.run(quick=True)
    assert "ADR-001.md: `body:` is written in frontmatter, but `body` is the document's prose" in capsys.readouterr().err
