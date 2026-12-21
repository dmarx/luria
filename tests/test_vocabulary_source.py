# tests/test_vocabulary_source.py
"""A vocabulary whose terms are a scheme's documents (`source:`).

A vocabulary is a shorthand for a tiny scheme; once its terms need
standing, history or relations, they want to be documents. Promotion
rewrites every value to a typed reference. A sourced vocabulary keeps the
values as they are — bare slugs, tagged as before — and reads its terms
off the documents, so the documents are the one place a term is defined
(DP-003) and every reader of the vocabulary goes on working.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from luria import adr_index as builder, config, lint

CONFIG = """\
issue_url: https://example.test/issues/{n}
vocabularies:
  statuses:
    Active: {}
    Retired: {}
  topics:
    label: Topics
    blurb: what an entry is about
    source: %s
schemes:
  TOPIC:
    dir: record/topics.d
    output: docs/topics
    render: index
    alias: TOPIC-{slug}
    fields:
      status: {vocabulary: statuses}
      slug: {unique: true}
  NOTE:
    dir: record/notes.d
    output: docs/notes
    render: index
    axis: tags
    fields:
      status: {vocabulary: statuses}
      tags: {vocabulary: topics, many: true}
%s"""


def _doc(path: Path, code: str, front: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\nstatus: Active\nversion: 1\n{front}"
                    f"date: '2026-01-01'\n---\n\n# {code}\n\nBody.\n")


def project(tmp_path, monkeypatch, *, source: str = "TOPIC",
            extra: str = "") -> Path:
    (tmp_path / "luria.yaml").write_text(CONFIG % (source, extra))
    topics = tmp_path / "record/topics.d"
    _doc(topics / "TOPIC-001.md", "TOPIC-001",
         "title: Ecology\nslug: ecology\nsummary: organisms and places\n")
    _doc(topics / "TOPIC-002.md", "TOPIC-002",
         "title: Endosymbiosis\nslug: endosymbiosis\n")
    _doc(tmp_path / "record/notes.d/NOTE-001.md", "NOTE-001",
         "title: A note\ntags:\n- endosymbiosis\n- ecology\n")
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    return tmp_path


def test_the_terms_are_the_schemes_documents(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    cfg = config.current()
    assert cfg.vocabularies["topics"] == {
        "ecology": {"label": "Ecology", "blurb": "organisms and places",
                    "code": "TOPIC-001"},
        "endosymbiosis": {"label": "Endosymbiosis", "code": "TOPIC-002"}}
    # The vocabulary still describes itself.
    assert cfg.vocabulary_meta["topics"]["label"] == "Topics"


def _source_only(root: Path) -> None:
    """The vocabulary reduced to its `source`, the scheme describing itself."""
    cfg = root / "luria.yaml"
    cfg.write_text(cfg.read_text().replace(
        "    label: Topics\n    blurb: what an entry is about\n", "").replace(
        "  TOPIC:\n", "  TOPIC:\n    title: Topic\n"
                     "    blurb: One per thing an entry can be about.\n"))
    config.reset()


def test_a_source_alone_is_described_by_its_scheme(tmp_path, monkeypatch):
    """The scheme is the set's description: a sourced vocabulary that says
    nothing of itself reads the scheme's title and blurb, rather than
    leaving every reader of its label and blurb with nothing (DP-003)."""
    _source_only(project(tmp_path, monkeypatch))
    cfg = config.current()
    assert cfg.vocabulary_meta["topics"]["label"] == "Topic"
    assert cfg.vocabulary_meta["topics"]["blurb"] == (
        "One per thing an entry can be about.")
    tags = next(v for v in cfg.schemes["NOTE"].vocabularies
                if v.field == "tags")
    assert (tags.label, tags.blurb) == (
        "Topic", "One per thing an entry can be about.")


def test_a_value_page_says_what_its_set_is_from_the_scheme(tmp_path,
                                                         monkeypatch):
    root = project(tmp_path, monkeypatch, extra="""\
views:
  note-tags:
    each: NOTE.tags
    template: luria:scheme-value.md.j2
    output: docs/notes/tags/{term}.md
""")
    _source_only(root)
    builder.run()
    page = (root / "docs/notes/tags/ecology.md").read_text()
    assert "*Topic — One per thing an entry can be about.*" in page


def test_the_values_stay_bare_slugs_and_lint_clean(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    errors: list[str] = []
    lint.check_contracts(errors)
    assert errors == [], errors
    assert "tags:\n- endosymbiosis" in \
        (root / "record/notes.d/NOTE-001.md").read_text()


def test_a_value_no_document_defines_is_a_finding(tmp_path, monkeypatch):
    """Closed, as a vocabulary is by default: a new term is a new document,
    then a tag."""
    root = project(tmp_path, monkeypatch)
    _doc(root / "record/notes.d/NOTE-002.md", "NOTE-002",
         "title: Another\ntags: [botany]\n")
    config.reset()
    errors: list[str] = []
    lint.check_contracts(errors)
    assert any("botany" in e for e in errors), errors


def test_a_term_filed_under_a_temporary_code_counts(tmp_path, monkeypatch):
    """A topic filed in the same pull request as its first use has no
    number yet; its tag must not be a finding until it does."""
    root = project(tmp_path, monkeypatch)
    _doc(root / "record/topics.d/TOPIC-tmpabcde.md", "TOPIC-tmpabcde",
         "title: Botany\nslug: botany\n")
    config.reset()
    terms = config.current().vocabularies["topics"]
    assert terms["botany"]["code"] == "TOPIC-tmpabcde"


def test_the_axis_and_views_render_a_page_per_term(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, extra="""\
views:
  topic:
    each: topics
    template: record/views.d/topic.md.j2
    output: docs/topic/{term}.md
  note-tags:
    each: NOTE.tags
    template: luria:scheme-value.md.j2
    output: docs/notes/tags/{term}.md
""")
    tpl = root / "record/views.d/topic.md.j2"
    tpl.parent.mkdir(parents=True)
    tpl.write_text("# {{ term }}\n")
    config.reset()
    assert sorted(config.current().views) == [
        "note-tags", "topic/ecology", "topic/endosymbiosis"]
    out = builder.outputs()
    assert root / "docs/notes/tags/ecology.md" in out


def test_the_fields_read_can_be_named(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch,
            source="{scheme: TOPIC, key: title, label: slug}")
    terms = config.current().vocabularies["topics"]
    assert terms["Ecology"]["label"] == "ecology"


@pytest.mark.parametrize("source, front, match", [
    ("NOPE", "", "names no scheme"),
    ("{scheme: TOPIC, colour: red}", "", "colour"),
    ("TOPIC", "title: Twin\nslug: ecology\n", "ecology"),
    ("TOPIC", "title: Unslugged\n", "TOPIC-003"),
])
def test_what_cannot_be_read_is_refused(tmp_path, monkeypatch, source, front,
                                        match):
    """Refused at load, not read as fewer terms: a closed vocabulary missing
    a term reports every use of it as a violation, and one that silently
    takes the second of two documents for a slug points at the wrong one."""
    root = project(tmp_path, monkeypatch, source=source)
    if front:
        _doc(root / "record/topics.d/TOPIC-003.md", "TOPIC-003", front)
    config.reset()
    with pytest.raises(ValueError, match=match):
        config.current()


def test_terms_and_a_source_together_are_refused(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch)
    cfg = root / "luria.yaml"
    cfg.write_text(cfg.read_text().replace(
        "    source: TOPIC\n", "    source: TOPIC\n    terms: {x: {}}\n"))
    config.reset()
    with pytest.raises(ValueError, match="one or the other"):
        config.current()
