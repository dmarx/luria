# tests/test_view_each.py
"""A view may render once per term of a vocabulary (`each:`).

<!-- unresolved-ok-block: CLAIM-001 — fixture codes, not this record's -->
One template, one output per term: a page per work, per line, per topic.
The output names the term with `{term}` in its file name, the template reads
the term as `term`, and the directory the pages land in is the generator's,
so a page whose term was retired is an orphan like a stale tag page.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from _config import merged
from luria import adr_index, config, views
from test_views import BASE, CLAIM_1, CLAIM_2, body_of, write

EACH = """
views:
  topic:
    each: topics
    template: record/views.d/topic.md.j2
    output: docs/topics/{term}.md
"""

TEMPLATE = ("# {{ term.label }}\n\n{{ term.blurb }}\n\n"
            "{% for c in docs('CLAIM', tags=term.value) %}"
            "- {{ c.code }}\n{% endfor %}")


def _load(root: Path, monkeypatch, *parts: str) -> None:
    write(root, "luria.yaml", merged(BASE, *parts))
    monkeypatch.setenv("LURIA_ROOT", str(root))
    config.reset()
    adr_index.forget_documents()


@pytest.fixture
def record(tmp_path, monkeypatch):
    _load(tmp_path, monkeypatch, EACH)
    write(tmp_path, "record/claims.d/CLAIM-001.md", CLAIM_1)
    write(tmp_path, "record/claims.d/CLAIM-002.md", CLAIM_2)
    write(tmp_path, "record/views.d/topic.md.j2", TEMPLATE)
    yield tmp_path
    config.reset()


def test_one_view_per_term(record):
    found = config.current().views
    assert {"topic/alpha", "topic/beta"} <= set(found)
    assert "topic" not in found
    assert found["topic/alpha"].output == record / "docs/topics/alpha.md"
    assert found["topic/alpha"].where == "views.topic/alpha"


def test_each_page_reads_its_own_term(record):
    out = views.outputs()
    alpha = body_of(out[record / "docs/topics/alpha.md"])
    beta = body_of(out[record / "docs/topics/beta.md"])
    assert alpha.startswith("# Alpha\n\nthe first\n")
    assert "CLAIM-001" in alpha and "CLAIM-002" in alpha
    assert beta.startswith("# Beta\n\nthe second\n")
    assert "CLAIM-001" not in beta and "CLAIM-002" in beta


def test_the_stamp_names_the_shared_template(record):
    out = views.outputs()
    assert "record/views.d/topic.md.j2" in out[record / "docs/topics/beta.md"]


def test_a_page_whose_term_is_gone_is_an_orphan(record):
    write(record, "docs/topics/gamma.md", "left from a retired term\n")
    rendered = views.outputs()
    assert record / "docs/topics/gamma.md" in adr_index.orphans(rendered)
    assert record / "docs/topics/alpha.md" not in adr_index.orphans(rendered)


def test_an_unknown_vocabulary_is_refused(tmp_path, monkeypatch):
    _load(tmp_path, monkeypatch, EACH.replace("each: topics", "each: nope"))
    with pytest.raises(ValueError, match=r"views\.topic.*nope.*topics"):
        config.current()


def test_each_without_the_placeholder_is_refused(tmp_path, monkeypatch):
    # Every term would render into one file, the last one winning.
    _load(tmp_path, monkeypatch, EACH.replace("{term}.md", "all.md"))
    with pytest.raises(ValueError, match=r"views\.topic.*\{term\}"):
        config.current()


def test_the_placeholder_without_each_is_refused(tmp_path, monkeypatch):
    # Otherwise it renders one file literally named `{term}.md`.
    _load(tmp_path, monkeypatch, EACH.replace("    each: topics\n", ""))
    with pytest.raises(ValueError, match=r"views\.topic.*each"):
        config.current()


def test_the_placeholder_belongs_in_the_file_name(tmp_path, monkeypatch):
    _load(tmp_path, monkeypatch,
          EACH.replace("docs/topics/{term}.md", "docs/{term}/README.md"))
    with pytest.raises(ValueError, match=r"views\.topic.*file name"):
        config.current()


def test_a_term_that_is_no_file_name_is_refused(tmp_path, monkeypatch):
    _load(tmp_path, monkeypatch, EACH, """
vocabularies:
  topics:
    terms:
      ../escape: {label: Escape}
""")
    with pytest.raises(ValueError, match=r"views\.topic.*\.\./escape"):
        config.current()


def test_a_term_view_is_pinned_by_its_own_name(record, monkeypatch):
    _load(record, monkeypatch, EACH + "    pin: true\n")
    found = config.current().views
    assert found["topic/alpha"].pin and found["topic/beta"].pin


def test_the_pages_need_no_docs_index_entry(record):
    """The pages' directory is the generator's, as a tag directory is, so the
    docs index links the entrypoint and is not asked to list each page."""
    from luria import lint
    write(record, "docs/README.md", "# Docs\n")
    write(record, "docs/topics/alpha.md", "# Alpha\n")
    write(record, "docs/topics/beta.md", "# Beta\n")
    write(record, "docs/notes/hand.md", "# A page a writer added\n")
    errors: list[str] = []
    lint.check_docs_index(errors)
    assert not any("topics/" in e for e in errors), errors
    assert any("notes/hand.md" in e for e in errors), errors
