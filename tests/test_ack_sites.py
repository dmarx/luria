# tests/test_ack_sites.py
"""`luria ack` writes a directive only where it is a comment (#320, #321).

It wrote one on the line above every citation, whatever that line was: inside
a docstring, where `#` is text and acknowledges nothing, and inside
frontmatter, where `<!-- -->` became part of a field's value or broke the
YAML. Each test asks the scan whether the citation is excused, rather than
only what was written."""
# unresolved-ok-file: ADR-777, ADR-778 — fixture codes that name no document
import pytest
import yaml

from _config import code_role, merged
from _scheme import decision

from luria import ack, config, ref_status


@pytest.fixture
def page(project):
    decision(project, 1, "Active")
    (project / "luria.yaml").write_text(
        merged((project / "luria.yaml").read_text(), code_role("*.py")))
    config.reset()

    def write(body: str, name: str = "CONTRIBUTING.md"):
        path = project / name
        path.write_text(body)
        return path
    return write


def _loud() -> list:
    docs = ref_status.load_docs()
    return ref_status.dangling(ref_status.scan(docs=docs), docs)


def _meta(path) -> dict:
    return yaml.safe_load(path.read_text().split("---\n")[1])


FRONTMATTER = {
    "a folded value": "summary: >-\n  What converged, and why\n  (ADR-777), is split.\n",
    "a one-line value": "summary: as ADR-777 said\n",
    "a list": "influenced_by:\n- ADR-001\n- ADR-777\n",
    "a nested list": "history:\n- version: 2\n  note: as ADR-777 said\n",
}


@pytest.mark.parametrize("field", FRONTMATTER.values(), ids=FRONTMATTER)
def test_a_frontmatter_site_gets_a_yaml_comment_above_its_key(page, field):
    path = page(f"---\ntitle: 'A page'\n{field}---\n\nProse.\n")
    before = _meta(path)
    assert _loud(), "the citation is reported to begin with"
    assert ack.write("ADR-777", "another project's") == ["CONTRIBUTING.md:3"]
    assert _meta(path) == before, "the fields say what they said"
    assert path.read_text().splitlines()[2] == \
        "# unresolved-ok: ADR-777 — another project's"
    assert _loud() == []


def test_two_citations_under_one_key_take_one_directive(page):
    path = page("---\nsummary: >-\n  ADR-777 and\n  ADR-777 again\n---\n\nX\n")
    assert len(ack.write("ADR-777", "why")) == 1
    assert path.read_text().count("unresolved-ok") == 1 and _loud() == []


DOCSTRING = '"""What this does.\n\nAs ADR-777 says.\n"""\n'


def test_a_docstring_site_is_refused_and_left_alone(page):
    path = page(DOCSTRING, "m.py")
    with pytest.raises(SystemExit) as stop:
        ack.write("ADR-777", "why")
    said = str(stop.value)
    assert "m.py:3" in said and "--scope file" in said
    assert path.read_text() == DOCSTRING


def test_the_sites_that_can_take_one_still_do(page):
    path = page(DOCSTRING + "\nX = 1  # per ADR-777\n", "m.py")
    with pytest.raises(SystemExit) as stop:
        ack.write("ADR-777", "why")
    assert "m.py:3" in str(stop.value) and "m.py:6" in str(stop.value)
    assert path.read_text() == (
        DOCSTRING + "\n# unresolved-ok: ADR-777 — why\nX = 1  # per ADR-777\n")


def test_file_scope_reaches_a_docstring(page):
    page(DOCSTRING, "m.py")
    assert ack.write("ADR-777", "why", scope="file") == ["m.py:1"]
    assert _loud() == []


def test_file_scope_keeps_a_shebang_and_a_coding_line_first(page):
    head = "#!/usr/bin/env python3\n# -*- coding: utf-8 -*-\n"
    path = page(head + DOCSTRING, "m.py")
    assert ack.write("ADR-777", "why", scope="file") == ["m.py:3"]
    assert path.read_text().startswith(head) and _loud() == []


def test_a_fenced_site_put_under_the_lint_is_refused(page):
    body = "<!-- unexempt: codeblock -->\n```text\none\nper ADR-777\n```\n"
    path = page(body)
    assert _loud()
    with pytest.raises(SystemExit):
        ack.write("ADR-777", "why")
    assert path.read_text() == body


def test_an_expiry_already_past_is_still_written(page):
    path = page("per ADR-777\n")
    ack.write("ADR-777", "why", until="2020-01-01")
    assert "until 2020-01-01" in path.read_text()
