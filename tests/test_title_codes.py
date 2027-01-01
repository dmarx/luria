# tests/test_title_codes.py
"""A title that cites a code is its own finding, and the repair leaves the
heading that copies the title alone (#393).

The lint used to ask for the code in the heading to be linked, the repair
linked it, and the lint then found `title:` and the heading disagreeing:
three steps, none of which said the title was what was wrong."""
import pytest

from _config import merged
from luria import config, doc_refs, lint

CONFIG = """
schemes:
  ADR: {dir: record/decisions.d}
remotes:
  LU: {repo: dmarx/luria}
"""


@pytest.fixture
def record(tmp_path, monkeypatch):
    (tmp_path / "luria.yaml").write_text(merged(CONFIG))
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()

    def write(number: int, title: str, heading: str | None = None,
              body: str = "Prose."):
        path = tmp_path / f"record/decisions.d/ADR-{number:03d}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"---\nstatus: Active\ntitle: '{title}'\n---\n\n"
                        f"# {path.stem}: {heading or title}\n\n{body}\n")
        config.reset()
        return path
    write(1, "First")
    return write


def _findings(title: str, heading: str | None = None) -> list[str]:
    errors: list[str] = []
    lint.check_title(errors, "record/decisions.d/ADR-002.md", {"title": title},
                     f"# ADR-002: {heading or title}\n")
    return errors


@pytest.mark.parametrize("code", ["ADR-001", "ADR-tmpabcde", "LU-ADR-048"])  # unresolved-ok: ADR-tmpabcde — a shape
def test_a_title_citing_a_code_is_a_violation(record, code):
    [said] = _findings(f"Revisits {code} on naming")
    assert code in said and "title" in said and "in words" in said


def test_a_heading_an_earlier_repair_linked_is_one_finding(record):
    [said] = _findings("Revisits ADR-001", "Revisits [ADR-001](ADR-001.md)")
    assert "cites ADR-001" in said


@pytest.mark.parametrize("title", ["Revisits `ADR-001` on naming",
                                   "Files are UTF-8", "Scores on GPT-4",
                                   "Phase 2 of #448"])
def test_a_mention_a_lookalike_and_an_issue_pass(record, title):
    assert _findings(title) == []


def test_the_repair_links_the_body_and_not_the_heading(record):
    path = record(2, "Revisits ADR-001", body="See ADR-001.")
    text, n = doc_refs.linkify(path.read_text(), path)
    assert n == 1
    assert "# ADR-002: Revisits ADR-001\n" in text
    assert "See [ADR-001](ADR-001.md)." in text


def test_a_page_with_no_title_still_has_its_heading_linked(record, tmp_path):
    page = tmp_path / "README.md"
    text, n = doc_refs.linkify("# About ADR-001\n", page)
    assert n == 1 and "[ADR-001]" in text
