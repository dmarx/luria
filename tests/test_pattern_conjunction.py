# tests/test_pattern_conjunction.py
"""A node's inline `WHERE` may join comparisons of its own fields with `AND`
and `OR`, grouped by parentheses.

The case that asked for it: "retired, and not citable" — a status in one
declared group and outside another, which no single comparison says and the
property map (equality only) cannot. `OR` came with it, because "two
patterns" is two warning classes, two baselines and two acknowledgement
names for one rule. The comparisons stay on the node they test, so the rule
is still read in the line (ADR-125). A comparison set that can match
nothing — every word one comparison admits, another excludes — is refused
at load, because a pattern that matches nothing reads as a clean record
(DP-015).
"""
from __future__ import annotations

from pathlib import Path

import pytest

from _config import merged
from luria import config
from luria.patterns import PatternError, parse

SCHEMES = """
vocabularies:
  statuses:
    Active: in force
    Answered: settled, still citable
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
          citable: {tags: [Active, Answered]}
          retired: {tags: [Answered, Superseded, Rejected]}
          settled: {tags: [Answered]}
    references:
      rests_on: {scheme: CLAIM, many: true, required: false}
"""


def load(tmp_path: Path, monkeypatch, patterns: dict) -> config.Config:
    (tmp_path / "luria.yaml").write_text(merged(SCHEMES,
                                                {"patterns": patterns}))
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    return config.load(tmp_path)


def test_and_joins_comparisons_in_written_order():
    node = parse("p", "(c:CLAIM WHERE c.status IN retired "
                      "AND NOT c.status IN citable)").first
    assert [(t.field, t.op, t.group) for t in node.tests] == [
        ("status", "in", "retired"), ("status", "not in", "citable")]


def test_and_is_case_insensitive_and_takes_any_comparison():
    node = parse("p", "(c:CLAIM WHERE c.status <> 'Active' and "
                      "c.kind IN ['x', 'y'] And NOT c.status IN "
                      "['Rejected'])").first
    assert [t[:3] for t in node.tests] == [
        ("status", "<>", ("Active",)), ("kind", "in", ("x", "y")),
        ("status", "not in", ("Rejected",))]


def test_every_comparison_names_the_node_it_sits_in():
    with pytest.raises(PatternError, match="names `d`"):
        parse("p", "(c:CLAIM WHERE c.status <> 'Active' AND "
                   "d.status <> 'Rejected')")


def alternatives(text: str) -> list[list[tuple]]:
    return [[t[:3] for t in alt] for alt in parse("p", text).first.where]


def test_or_makes_alternatives_and_binds_looser_than_and():
    assert alternatives("(c:CLAIM WHERE c.status <> 'Active' OR c.kind IN "
                        "['x'] AND c.status IN ['Rejected'])") == [
        [("status", "<>", ("Active",))],
        [("kind", "in", ("x",)), ("status", "in", ("Rejected",))]]


def test_parentheses_group_and_distribute():
    assert alternatives("(c:CLAIM WHERE (c.status <> 'Active' or "
                        "c.kind IN ['x']) AND NOT c.status IN "
                        "['Rejected'])") == [
        [("status", "<>", ("Active",)), ("status", "not in", ("Rejected",))],
        [("kind", "in", ("x",)), ("status", "not in", ("Rejected",))]]


def test_a_node_without_or_is_one_alternative():
    node = parse("p", "(c:CLAIM WHERE c.status <> 'Active')").first
    assert len(node.where) == 1 and node.tests == node.where[0]


def test_too_many_alternatives_are_refused():
    clause = " AND ".join(f"(c.status <> 'a{i}' OR c.kind <> 'b{i}')"
                          for i in range(7))
    with pytest.raises(PatternError, match="128 alternatives"):
        parse("p", f"(c:CLAIM WHERE {clause})")


@pytest.mark.parametrize("text, says", [
    ("(c:CLAIM WHERE c.status <> 'a' XOR c.kind <> 'b')", "`XOR`"),
    ("(c:CLAIM WHERE NOT (c.status IN ['a'] OR c.kind IN ['b']))",
     "NOT c.status IN"),
])
def test_what_stays_out_is_refused_by_name(text, says):
    with pytest.raises(PatternError) as caught:
        parse("p", text)
    assert says in str(caught.value)


def test_load_resolves_each_group_in_the_conjunction(tmp_path, monkeypatch):
    cfg = load(tmp_path, monkeypatch, {
        "gone": "(c:CLAIM WHERE c.status IN retired "
                "AND NOT c.status IN citable)"})
    assert [t[:3] for t in cfg.patterns["gone"].parsed.first.tests] == [
        ("status", "in", ("Answered", "Rejected", "Superseded")),
        ("status", "not in", ("Active", "Answered"))]


@pytest.mark.parametrize("match", [
    "(c:CLAIM WHERE c.status IN settled AND NOT c.status IN citable)",
    "(c:CLAIM WHERE c.status IN ['Active'] AND c.status <> 'Active')",
    "(c:CLAIM) WHERE NOT (c)-[:rests_on]->(d:CLAIM WHERE d.status IN "
    "settled AND NOT d.status IN retired)",
])
def test_a_conjunction_that_can_match_nothing_is_refused(
        tmp_path, monkeypatch, match):
    with pytest.raises(ValueError) as caught:
        load(tmp_path, monkeypatch, {"p": match})
    message = str(caught.value)
    assert message.startswith("luria.yaml: patterns.p: ")
    assert "matches no document" in message


def test_an_alternative_that_can_match_nothing_is_refused(
        tmp_path, monkeypatch):
    """Even beside one that can: a dead branch of an `OR` reads as a rule
    that is checked, and is not."""
    with pytest.raises(ValueError, match="matches no document"):
        load(tmp_path, monkeypatch, {
            "p": "(c:CLAIM WHERE c.status IN ['Active'] OR c.status IN "
                 "settled AND NOT c.status IN citable)"})


def test_groups_resolve_in_every_alternative(tmp_path, monkeypatch):
    cfg = load(tmp_path, monkeypatch, {
        "p": "(c:CLAIM WHERE c.status IN settled OR c.status IN retired)"})
    assert [[t.values for t in alt]
            for alt in cfg.patterns["p"].parsed.first.where] == [
        [("Answered",)], [("Answered", "Rejected", "Superseded")]]


def test_disjoint_memberships_are_not_refused(tmp_path, monkeypatch):
    """A list field may hold a word of each list, so two `IN` tests with
    nothing in common can both hold of one document."""
    cfg = load(tmp_path, monkeypatch, {
        "p": "(c:CLAIM WHERE c.status IN ['Active'] AND "
             "c.status IN ['Rejected'])"})
    assert len(cfg.patterns["p"].parsed.first.tests) == 2
