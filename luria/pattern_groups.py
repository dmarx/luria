# luria/pattern_groups.py
"""A pattern test naming a declared group, resolved to the group's words.

`(c:CLAIM WHERE c.status IN retired)` parses with the group's name and no
values (`patterns.Node.group`); this fills the values from the `groups:`
the node's scheme declares on that field, so the lowering in
`pattern_rules` sees an ordinary membership test. What a group means is the
record's: luria interprets no group name (ADR-167). A name that
resolves to nothing is refused, never read as an empty set, because an
empty set matches nothing and reads as a clean record (DP-015).
"""
from __future__ import annotations

from dataclasses import replace

from .patterns import Node, Path, Pattern, PatternError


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
    if not any(n.group for p in (pattern.path, *pattern.negations)
               for n in p.nodes):
        return pattern
    return replace(pattern, path=path(pattern.path),
                   negations=tuple(path(p) for p in pattern.negations))


def _node(node: Node, schemes: dict, where: str) -> Node:
    if not node.group or node.label not in schemes:
        return node
    field, op, _ = node.test
    found = words(schemes[node.label], field, node.group,
                  where + f"`{node.var}.{field} IN {node.group}`: ")
    return replace(node, test=(field, op, found))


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
