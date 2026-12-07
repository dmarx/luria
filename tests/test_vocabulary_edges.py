# tests/test_vocabulary_edges.py
"""A field drawing from a sourced vocabulary is a typed edge to the term's
document.

A sourced vocabulary's terms are documents (ADR-156), so `tags:
[endosymbiosis]` names TOPIC-002 as surely as `tags: [TOPIC-002]` would. The
value stays a slug; the graph reads it as the document it spells. A pattern
can then walk from an entry's tags into the terms' own relations — up a
`broader` hierarchy, for instance — without any entry carrying its tags'
ancestors.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from luria import config, edges, pattern_rules

CONFIG = """\
issue_url: https://example.test/issues/{n}
vocabularies:
  statuses:
    Active: {}
  topics:
    source: TOPIC
  kinds:
    essay: {}
schemes:
  TOPIC:
    dir: record/topics.d
    output: docs/topics
    active: Active
    render: index
    fields:
      status: {vocabulary: statuses}
      slug: {unique: true}
    references:
      broader: {scheme: TOPIC, many: true, required: false}
  NOTE:
    dir: record/notes.d
    output: docs/notes
    active: Active
    render: index
    fields:
      status: {vocabulary: statuses}
      tags: {vocabulary: topics, many: true}
      kind: {vocabulary: kinds}
%s"""

UNDER = "(n:NOTE)-[:tags]->(t:TOPIC)-[:broader*]->(p:TOPIC)"


def _doc(path: Path, front: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\nstatus: Active\nversion: 1\n{front}"
                    f"date: '2026-01-01'\n---\n\n# {path.stem}\n")


def project(tmp_path, monkeypatch, patterns: dict[str, str] | None = None,
            note: str = "tags: [endosymbiosis]\n") -> Path:
    block = "".join(f"  {k}: '{v}'\n" for k, v in (patterns or {}).items())
    (tmp_path / "luria.yaml").write_text(
        CONFIG % (f"patterns:\n{block}" if block else ""))
    topics = tmp_path / "record/topics.d"
    _doc(topics / "TOPIC-001.md", "title: Natural sciences\nslug: sciences\n")
    _doc(topics / "TOPIC-002.md",
         "title: Ecology\nslug: ecology\nbroader: [TOPIC-001]\n")
    _doc(topics / "TOPIC-003.md",
         "title: Endosymbiosis\nslug: endosymbiosis\nbroader: [TOPIC-002]\n")
    _doc(tmp_path / "record/notes.d/NOTE-001.md",
         f"title: A note\nkind: essay\n{note}")
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    return tmp_path


def test_a_tag_is_an_edge_to_its_terms_document(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    assert [(e.relation, e.target)
            for e in edges.graph().outbound("NOTE-001")] == [
        ("tags", "TOPIC-003")]


def test_a_plain_vocabulary_is_no_edge(tmp_path, monkeypatch):
    """`kind: essay` names a word, not a document."""
    project(tmp_path, monkeypatch)
    assert all(e.relation != "kind" for e in edges.graph().edges)


def test_a_value_no_document_spells_is_no_edge(tmp_path, monkeypatch):
    """The closed field's finding is the lint's; the graph invents nothing."""
    project(tmp_path, monkeypatch, note="tags: [endosymbiosis, botany]\n")
    assert [e.target for e in edges.graph().outbound("NOTE-001")] == [
        "TOPIC-003"]


def test_a_pattern_walks_from_tags_up_the_hierarchy(tmp_path, monkeypatch):
    """An entry tagged with a term reaches every ancestor of it, though it
    carries only the term it was tagged with."""
    project(tmp_path, monkeypatch, {"under": UNDER})
    assert pattern_rules.edges("under") == {
        "NOTE-001": {"TOPIC-001", "TOPIC-002"}}


def test_a_pattern_reads_a_tag_from_the_terms_side(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch,
            {"tagged": "(t:TOPIC)<-[:tags]-(n:NOTE)"})
    assert pattern_rules.edges("tagged") == {"TOPIC-003": {"NOTE-001"}}


def test_a_hop_over_a_plain_vocabulary_is_still_refused(tmp_path,
                                                        monkeypatch):
    with pytest.raises(ValueError, match="kind"):
        project(tmp_path, monkeypatch,
                {"bad": "(n:NOTE)-[:kind]->(t:TOPIC)"})
        config.current()
