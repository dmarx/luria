# luria/pattern_groups.py
"""A pattern test naming a declared group, resolved to the group's words.

`(c:CLAIM WHERE c.status IN retired)` parses with the group's name and no
values (`patterns.Test.group`); this fills the values from the `groups:`
the node's scheme declares on that field, so the lowering in
`pattern_rules` sees an ordinary membership test. What a group means is the
record's: luria interprets no group name (ADR-167). A name that
resolves to nothing is refused, never read as an empty set, because an
empty set matches nothing and reads as a clean record (DP-015).

For the same reason a node alternative whose comparisons, once their words
are known, can hold of no document is refused here: `IN settled AND NOT IN
citable` where every settled word is citable. One dead branch of an `OR` is
refused too, beside live ones: it reads as a rule that is checked, and is
not. Only exclusion is decided — a membership test every word of which
another comparison of the same field excludes — because a list field may
hold a word of each of two disjoint `IN` lists.
"""
from __future__ import annotations

from dataclasses import replace

from .patterns import Node, Path, Pattern, PatternError, Test


def resolve(pattern: Pattern, schemes: dict, where: str) -> Pattern:
    """`pattern` with every group reference replaced by its words. A node
    whose label is not a scheme is left alone: that is the scheme check's
    refusal to make (`consistency.check_patterns`), in its own words."""
    def path(p: Path) -> Path:
        return replace(p, nodes=tuple(_node(n, schemes, where)
                                      for n in p.nodes))
    if pattern.variants:
        return replace(pattern, variants=tuple(
            resolve(v, schemes, where) for v in pattern.variants))
    if any(t.group for p in (pattern.path, *pattern.negations)
           for n in p.nodes for t in n.tests):
        pattern = replace(pattern, path=path(pattern.path),
                          negations=tuple(path(p) for p in pattern.negations))
    for p in (pattern.path, *pattern.negations):
        for node in p.nodes:
            _satisfiable(node, where)
    return pattern


def _node(node: Node, schemes: dict, where: str) -> Node:
    if node.label not in schemes or not any(t.group for t in node.tests):
        return node
    scheme = schemes[node.label]
    return replace(node, where=tuple(
        tuple(_test(t, scheme, node.var, where) for t in alt)
        for alt in node.where))


def _test(test: Test, scheme, var: str, where: str) -> Test:
    if not test.group:
        return test
    found = words(scheme, test.field, test.group,
                  where + f"`{var}.{test.field} IN {test.group}`: ")
    return test._replace(values=found)


def _satisfiable(node: Node, where: str) -> None:
    """Refuse a node alternative no document can match: some membership
    test all of whose words another comparison of the same field
    excludes."""
    for alt in node.where:
        _alternative(node, alt, where)


def _alternative(node: Node, alt: tuple[Test, ...], where: str) -> None:
    for test in alt:
        if test.op != "in" or not test.values:
            continue
        excluded = {v for t in alt if t.field == test.field
                    and t.op != "in" for v in t.values}
        if set(test.values) <= excluded:
            some = "has an alternative that " if len(node.where) > 1 else ""
            said = test.group or f"[{', '.join(test.values)}]"
            raise PatternError(
                where + f"`({node.var}:{node.label} ...)` {some}matches no "
                f"document: every word `{node.var}.{test.field} IN {said}` "
                f"admits ({', '.join(sorted(test.values))}) another "
                f"comparison excludes — a pattern that cannot match reads "
                f"as a clean record (DP-015); drop a comparison, or the "
                f"label whose groups make it empty")


def words(scheme, field: str, name: str, where: str) -> tuple[str, ...]:
    """The words of the group `name` that `scheme` declares on `field`, in
    sorted order, or a `PatternError` beginning with `where` that says what
    is declared instead. One lookup for patterns and views alike (DP-004)."""
    groups = scheme.tag_groups
    own = {g.name: g for g in groups if g.field == field}
    if name in own:
        return tuple(sorted(own[name].tags))
    elsewhere = sorted(g.field for g in groups if g.name == name)
    if elsewhere:
        raise PatternError(
            where + f"`{name}` is a group of `{elsewhere[0]}`, not of "
            f"`{field}` — a test compares one field's values with that "
            f"field's groups")
    if not own:
        raise PatternError(
            where + f"{scheme.prefix} declares no groups on `{field}` — "
            f"declare one under `schemes.{scheme.prefix}.fields.{field}."
            f"groups`, or list the words")
    raise PatternError(
        where + f"{scheme.prefix} declares no group `{name}` on `{field}` "
        f"(have: {', '.join(sorted(own))})")
