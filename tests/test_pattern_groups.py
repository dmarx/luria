# tests/test_pattern_groups.py
"""A pattern test may name a declared group instead of listing its words
(ADR-167, phase 1 of #448).

What a status means belongs to the record: a group on the status field
says which words are, say, retired. A pattern that has to repeat those
words is a hand-maintained copy of the group, and drifts the day a word
joins it (DP-003). So `p.status IN retired` reads the group, and a group
name nothing declares is refused at load rather than read as an empty set,
which would match nothing and look like a clean record (DP-015).
"""
from __future__ import annotations

from pathlib import Path

import pytest

from _config import merged
from luria import config
from luria.patterns import parse

SCHEMES = """
vocabularies:
  kinds: {x: an x, y: a y}
  statuses:
    Active: in force
    Proposed: not yet decided
    Deferred: set aside
    Superseded: replaced
    Rejected: decided against
schemes:
  CLAIM:
    dir: record/claims.d
    output: docs/claims
    fields:
      status:
        vocabulary: statuses
        groups:
          retired: {tags: [Superseded, Rejected]}
          pending: {tags: [Proposed, Deferred]}
      kind:
        vocabulary: kinds
        groups:
          ex: {tags: [x]}
    references:
      rests_on: {scheme: CLAIM, many: true, required: false}
  INF:
    dir: record/inferences.d
    output: docs/inferences
"""


def load(tmp_path: Path, monkeypatch, *parts) -> config.Config:
    (tmp_path / "luria.yaml").write_text(merged(SCHEMES, *parts))
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    return config.load(tmp_path)


def test_parsing_keeps_the_group_name_unresolved():
    node = parse("p", "(c:CLAIM WHERE c.status IN retired)").first
    assert node.tests == (("status", "in", (), "retired"),)


def test_a_group_name_may_carry_hyphens():
    node = parse("p", "(c:CLAIM WHERE NOT c.status IN in-force)").first
    assert node.tests[0][::3] == ("status", "in-force")
    assert node.tests[0].op == "not in"


def test_a_literal_list_names_no_group():
    node = parse("p", "(c:CLAIM WHERE c.status IN ['Active'])").first
    assert node.tests[0].group == ""


def test_load_resolves_the_group_to_its_words(tmp_path, monkeypatch):
    cfg = load(tmp_path, monkeypatch, {"patterns": {
        "gone": "(c:CLAIM WHERE c.status IN retired)"}})
    node = cfg.patterns["gone"].parsed.first
    assert node.tests[0][:3] == ("status", "in", ("Rejected", "Superseded"))


def test_not_in_a_group_resolves_too(tmp_path, monkeypatch):
    cfg = load(tmp_path, monkeypatch, {"patterns": {
        "live": "(c:CLAIM)-[:rests_on]->(d:CLAIM WHERE NOT d.status IN"
                " pending)"}})
    node = cfg.patterns["live"].parsed.last
    assert node.tests[0][:3] == ("status", "not in", ("Deferred", "Proposed"))


def test_a_group_inside_where_not_resolves(tmp_path, monkeypatch):
    cfg = load(tmp_path, monkeypatch, {"patterns": {
        "p": "(c:CLAIM) WHERE NOT (c)-[:rests_on]->"
             "(x:CLAIM WHERE x.status IN retired)"}})
    (negation,) = cfg.patterns["p"].parsed.negations
    assert negation.nodes[-1].tests[0].values == ("Rejected", "Superseded")


def test_an_undeclared_group_is_refused_naming_the_declared_ones(
        tmp_path, monkeypatch):
    with pytest.raises(ValueError) as caught:
        load(tmp_path, monkeypatch, {"patterns": {
            "gone": "(c:CLAIM WHERE c.status IN retird)"}})
    message = str(caught.value)
    assert message.startswith("luria.yaml: patterns.gone: ")
    assert "retird" in message
    assert "pending, retired" in message


def test_a_group_of_another_field_is_refused(tmp_path, monkeypatch):
    """`ex` is a group of `kind`; testing `status` against it would compare
    status words with kind words and match nothing."""
    with pytest.raises(ValueError) as caught:
        load(tmp_path, monkeypatch, {"patterns": {
            "p": "(c:CLAIM WHERE c.status IN ex)"}})
    assert "`ex` is a group of `kind`" in str(caught.value)


def test_a_scheme_with_no_groups_on_the_field_says_so(tmp_path, monkeypatch):
    with pytest.raises(ValueError) as caught:
        load(tmp_path, monkeypatch, {"patterns": {
            "p": "(i:INF WHERE i.status IN retired)"}})
    message = str(caught.value)
    assert "INF declares no groups on `status`" in message


def test_a_group_of_any_field_may_be_named(tmp_path, monkeypatch):
    cfg = load(tmp_path, monkeypatch, {"patterns": {
        "p": "(c:CLAIM WHERE c.kind IN ex)"}})
    assert cfg.patterns["p"].parsed.first.tests[0][:3] == ("kind", "in", ("x",))
