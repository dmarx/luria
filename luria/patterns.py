# luria/patterns.py
"""A named path pattern, parsed into the shape the lowering reads (#371).

    patterns:
      follows_from: (b:CLAIM)<-[:concludes]-(i:INF)<-[:premise_of]-(a:CLAIM)

The notation is Cypher's, restricted to what a path question needs: node
labels (schemes), typed directed hops (reference fields, `|` between
several), variable length on one hop, literal equality on a node's
frontmatter, inline comparisons of a node's own fields (`<>`, `IN`, `NOT
... IN`, joined by `AND` and `OR`), and `WHERE NOT` over a pattern. Everything else — `MATCH`,
`RETURN`, `OPTIONAL MATCH`, undirected edges, named edges, shortest path,
any write — is refused here, by name, at load. ADR-125 asks that a reader
see the rule in the line; a pattern is that, and a clause language around it
would not be.

**Why a grammar of luria's own** (the ADR's alternatives): no tool lowers
Cypher to clingo, so luria writes the lowering whatever parses, and a
general Cypher parser would hand it a whole query tree to walk down for the
path and then accept constructs this subset has to refuse in a second pass.
`patterns.lark` accepts only the subset.

**Refusals by name.** lark's own message is "unexpected token at column N",
which tells a person what the parser saw and nothing about what they meant.
So a failed parse is diagnosed first against the constructs people reach
for, and only an unrecognised mistake falls back to the column.

This module checks shape only: what a pattern *says*. Whether its labels
are schemes and its hops are declared references is the schema's question,
asked in `consistency.py` with every scheme in view.
"""
from __future__ import annotations

import functools
import itertools
import re
from dataclasses import dataclass, replace
from importlib import resources
from typing import NamedTuple

import lark


class PatternError(ValueError):
    """A pattern outside the subset, or one that cannot mean anything."""


class Test(NamedTuple):
    """One inline comparison of a node's own field. `op` is one of `<>`,
    `in` and `not in`. `group` names the field's declared group a
    membership test reads: its `values` are empty until
    `pattern_groups.resolve` fills them at load."""
    field: str
    op: str
    values: tuple[str, ...]
    group: str = ""


@dataclass(frozen=True)
class Node:
    """One position in a path. `var` is "" for an anonymous node; `bound`
    marks a bare `(c)` referring back to a node named earlier, whose label it
    carries. `where` is the node's inline comparisons in disjunctive
    normal form: alternatives, any of which may hold (`OR`), each a run of
    comparisons that must all hold (`AND`), in written order; () for a
    node with none."""
    var: str
    label: str
    props: tuple[tuple[str, str], ...]
    bound: bool = False
    where: tuple[tuple[Test, ...], ...] = ()

    @property
    def tests(self) -> tuple[Test, ...]:
        """Every comparison, across the alternatives: what the node reads."""
        return tuple(t for alt in self.where for t in alt)

    @property
    def labels(self) -> tuple[str, ...]:
        """Each label an alternation names (`CLAIM|ADR`), or the one."""
        return tuple(self.label.split("|")) if self.label else ()


@dataclass(frozen=True)
class Hop:
    """One typed edge between consecutive nodes. `right` is the arrow's
    direction: `-[:f]->` leaves the node before it, `<-[:f]-` the node after.
    `high` is None for an unbounded variable-length hop."""
    fields: tuple[str, ...]
    right: bool
    low: int = 1
    high: int | None = 1

    @property
    def variable(self) -> bool:
        return (self.low, self.high) != (1, 1)


@dataclass(frozen=True)
class Path:
    nodes: tuple[Node, ...]
    hops: tuple[Hop, ...]

    def near(self, i: int) -> Node:
        """The node hop `i` leaves: the one whose field holds the code."""
        return self.nodes[i] if self.hops[i].right else self.nodes[i + 1]

    def far(self, i: int) -> Node:
        """The node hop `i` lands on."""
        return self.nodes[i + 1] if self.hops[i].right else self.nodes[i]


@dataclass(frozen=True)
class Pattern:
    name: str
    source: str
    path: Path
    negations: tuple[Path, ...]
    # One single-label pattern per combination of an alternation's labels,
    # in written order; () when no node alternates. Every reading of what
    # a pattern means — the lowering, the scheme checks, a group's words —
    # reads `each`; this pattern's own labels (`CLAIM|ADR`) are for display.
    variants: tuple["Pattern", ...] = ()

    @property
    def each(self) -> tuple["Pattern", ...]:
        return self.variants or (self,)

    @property
    def first(self) -> Node:
        return self.path.nodes[0]

    @property
    def last(self) -> Node:
        return self.path.nodes[-1]

    @property
    def named(self) -> tuple[tuple[str, str], ...]:
        """(variable, label) of each node the match binds by name, in
        pattern order; anonymous and `WHERE NOT` nodes bind none."""
        return tuple(dict.fromkeys(
            (n.var, n.label) for n in self.path.nodes if n.var and not n.bound))


@functools.cache
def _parser() -> lark.Lark:
    grammar = resources.files(__package__).joinpath(
        "patterns.lark").read_text(encoding="utf-8")
    return lark.Lark(grammar, parser="lalr", maybe_placeholders=True)


def parse(name: str, source: str) -> Pattern:
    """`source` as a pattern, or a `PatternError` saying what is outside the
    subset."""
    where = f"luria.yaml: patterns.{name}: "
    text = str(source or "")
    if not text.strip():
        raise PatternError(where + "is empty — a pattern is a path, such as "
                           "`(a:LIT)-[:extends]->(b:LIT)`")
    try:
        tree = _parser().parse(text)
    except lark.UnexpectedInput as exc:
        raise PatternError(where + _diagnose(text, exc)) from None
    paths = [_path(where, p) for p in tree.children]
    whole = _bind(where, name, text.strip(), paths[0], paths[1:])
    combos = _combinations(where, paths)
    if len(combos) == 1:
        return whole
    variants = tuple(_bind(where, name, text.strip(), c[0], c[1:])
                     for c in combos)
    return replace(whole, variants=variants)


# An alternation multiplies: two nodes of 16 labels each are 256 variants,
# every one lowered and checked. Past this, a pattern is a sign the record
# wants a label it has not declared, not a bigger product.
MAX_VARIANTS = 256


def _combinations(where: str, paths: list) -> list[list]:
    """Each way to pick one label per alternating node, as the raw paths
    `_bind` reads, in written order."""
    slots = [(p, i) for p, (nodes, _) in enumerate(paths)
             for i, node in enumerate(nodes) if "|" in node[1]]
    choices = [paths[p][0][i][1].split("|") for p, i in slots]
    for (p, i), labels in zip(slots, choices):
        if len(set(labels)) != len(labels):
            twice = next(l for l in labels if labels.count(l) > 1)
            raise PatternError(
                where + f"`({paths[p][0][i][0]}:{paths[p][0][i][1]})` names "
                f"{twice} twice")
    total = 1
    for labels in choices:
        total *= len(labels)
    if total > MAX_VARIANTS:
        raise PatternError(
            where + f"its alternations make {total} variants, past the "
            f"{MAX_VARIANTS} a pattern may — split it, or name fewer labels")
    out = []
    for picked in itertools.product(*choices) if choices else [()]:
        copy = [(list(nodes), hops) for nodes, hops in paths]
        for (p, i), label in zip(slots, picked):
            node = copy[p][0][i]
            copy[p][0][i] = (node[0], label, *node[2:])
        out.append(copy)
    return out


# ── shape ──────────────────────────────────────────────────────────────────

def _path(where: str, tree: lark.Tree) -> tuple[list, list[Hop]]:
    nodes, hops = [], []
    for child in tree.children:
        if child.data == "node":
            var, labels, props, test = child.children
            label = "|".join(str(n) for n in labels.children) if labels else ""
            nodes.append((str(var or ""), label, _props(props),
                          _tests(where, var, label, test)))
        else:
            hops.append(_hop(where, child))
    return nodes, hops


def _literal(tree: lark.Tree) -> str:
    (token,) = tree.children
    text = str(token)
    return text[1:-1] if token.type == "STRING" else text


def _props(tree) -> tuple[tuple[str, str], ...]:
    if tree is None:
        return ()
    return tuple((str(prop.children[0]), _literal(prop.children[1]))
                 for prop in tree.children)


_OPS = {"unequal": "<>", "within": "in", "without": "not in"}


# `(a OR b) AND (c OR d) ...` multiplies out; past this a node's condition
# wants a group, which names the words once, not a longer formula.
MAX_ALTERNATIVES = 64


def _tests(where: str, var, label, tree) -> tuple[tuple[Test, ...], ...]:
    """A node's inline comparisons in disjunctive normal form. Each must
    name the node it sits in: a test of another node would be a join,
    which the subset leaves to hops."""
    if tree is None:
        return ()
    (expr,) = tree.children

    def dnf(t: lark.Tree) -> list[tuple[Test, ...]]:
        if t.data == "either":
            return [alt for child in t.children for alt in dnf(child)]
        if t.data == "both":
            out: list[tuple[Test, ...]] = [()]
            for child in t.children:
                out = [a + b for a in out for b in dnf(child)]
            return out
        return [(_test(where, var, label, t),)]

    alternatives = dnf(expr)
    if len(alternatives) > MAX_ALTERNATIVES:
        raise PatternError(
            where + f"`({var}:{label} WHERE ...)` multiplies out to "
            f"{len(alternatives)} alternatives, past the {MAX_ALTERNATIVES} "
            f"a node may — declare a group holding the words, and test "
            f"membership in it")
    return tuple(alternatives)


def _test(where: str, var, label, tree) -> Test:
    owner, field, rest = tree.children
    shown = f"({var or ''}{':' + str(label) if label else ''} WHERE ...)"
    if not var:
        raise PatternError(
            where + f"`{shown}` tests `{owner}.{field}`, but the node has no "
            f"name — name the node and test its own field, as "
            f"`({owner}:{label} WHERE {owner}.{field} ...)`")
    if str(owner) != str(var):
        raise PatternError(
            where + f"`{shown}` names `{owner}` — a node's `WHERE` tests "
            f"its own fields, so write `{var}.{field}`; a condition across "
            f"two nodes is a hop between them")
    if isinstance(rest, lark.Token):
        return Test(str(field), _OPS[tree.data], (), str(rest))
    if tree.data == "unequal":
        values = (_literal(rest),)
    else:
        values = tuple(_literal(v) for v in rest.children)
    return Test(str(field), _OPS[tree.data], values)


def _hop(where: str, tree: lark.Tree) -> Hop:
    var, types, length = tree.children
    fields = tuple(str(t) for t in types.children)
    if var is not None:
        raise PatternError(
            where + f"`[{var}:{'|'.join(fields)}]` is a named edge, which is "
            f"not in the subset — a hop is identified by its field, so write "
            f"`[:{'|'.join(fields)}]`")
    low, high = 1, 1
    if length is not None:
        first, dots, last = length.children
        if dots is None:
            low = high = int(first) if first is not None else 1
            if first is None:
                high = None
        else:
            low = int(first) if first is not None else 1
            high = int(last) if last is not None else None
        if low < 1:
            raise PatternError(
                where + f"`*{low}..` — a variable-length hop takes at least 1 "
                f"step; a pattern whose two ends may be one document says "
                f"nothing about how they connect")
        if high is not None and high < low:
            raise PatternError(where + f"`*{low}..{high}` — the upper bound "
                               f"is below the lower, so nothing can match")
    return Hop(fields, right=tree.data == "right", low=low, high=high)


def _bind(where: str, name: str, source: str, main, negated) -> Pattern:
    """Resolve each bare `(c)` to the label bound earlier, and refuse what
    cannot mean anything: a node with no label to stand on, a name bound
    twice, a variable-length hop under `WHERE NOT`."""
    labels: dict[str, str] = {}

    def resolve(raw_nodes, shared: bool) -> tuple[Node, ...]:
        local = dict(labels)
        out = []
        for var, label, props, tests in raw_nodes:
            tests = {"where": tests}
            if not label and not shared and var not in local:
                # Inside a `WHERE NOT`, an unlabelled node is any document:
                # where a successor lives is the field's to say, not the
                # pattern's.
                if var:
                    local[var] = ""
                out.append(Node(var, "", props, **tests))
                continue
            if not label:
                if not var:
                    raise PatternError(where + "`()` needs a label — a node's "
                                       "label is the scheme it stands on")
                if var not in local:
                    raise PatternError(
                        where + f"`({var})` refers to `{var}`, which is not "
                        f"bound earlier in the pattern — a node needs a label "
                        f"(its scheme) the first time it appears")
                out.append(Node(var, local[var], props, bound=True,
                                **tests))
                continue
            if var and var in local:
                raise PatternError(
                    where + f"`({var}:{label})` — `{var}` is already bound; "
                    f"refer back to it as `({var})`")
            if var:
                local[var] = label
            out.append(Node(var, label, props, **tests))
        if shared:
            labels.update(local)
        return tuple(out)

    nodes, hops = main
    path = Path(resolve(nodes, shared=True), tuple(hops))
    negations = []
    for nodes, hops in negated:
        if any(h.variable for h in hops):
            raise PatternError(
                where + "`WHERE NOT` takes a fixed path, not a "
                "variable-length one — negation over a closure is the "
                "recursion through negation the logic core cannot evaluate "
                "deterministically")
        negation = Path(resolve(nodes, shared=False), tuple(hops))
        _any_lands_only(where, negation)
        negations.append(negation)
    return Pattern(name, source, path, tuple(negations))


def _any_lands_only(where: str, path: Path) -> None:
    """Refuse what an unlabelled node cannot take: with no scheme there is
    no field to read and none to leave by, so hops only land on it."""
    for node in path.nodes:
        if not node.label and (node.props or node.tests):
            raise PatternError(
                where + f"`({node.var})` has no label, so it reads no field — "
                f"it stands on any document, and only a scheme says what "
                f"fields a document holds")
    for h, hop in enumerate(path.hops):
        if not path.near(h).label:
            raise PatternError(
                where + f"`({path.near(h).var})` has no label, so no hop "
                f"leaves it — a hop follows a field its scheme declares; "
                f"an unlabelled node is only where hops land")


# ── refusals by name ───────────────────────────────────────────────────────

_CLAUSES = ("WITH", "UNWIND", "ORDER BY", "LIMIT", "SKIP", "UNION", "CALL")
_WRITES = ("CREATE", "MERGE", "SET", "DELETE", "DETACH", "REMOVE")


def _diagnose(text: str, exc: lark.UnexpectedInput) -> str:
    """The construct a failed parse most likely reached for, in words."""
    bare = re.sub(r"'[^']*'|\"[^\"]*\"", "''", text)

    def has(pattern: str) -> bool:
        return re.search(pattern, bare, re.IGNORECASE) is not None

    if has(r"^\s*match\b"):
        return ("write the pattern without `MATCH` — luria adds it, and the "
                "pattern is the whole query")
    if has(r"\boptional\s+match\b"):
        return ("`OPTIONAL MATCH` is not in the subset — a pattern matches "
                "whole or not at all")
    if has(r"\breturn\b"):
        return ("`RETURN` is not in the subset — a pattern's nodes are its "
                "result, and what reads it decides which it shows")
    if has(r"\b(all)?shortestpath\b"):
        return "`shortestPath` is not in the subset"
    for word in _WRITES:
        if has(rf"\b{word}\b"):
            return f"`{word}` writes, and a pattern only reads"
    for word in _CLAUSES:
        if has(r"\b" + word.replace(" ", r"\s+") + r"\b"):
            return f"`{word}` is not in the subset — a pattern is one path"
    inline = r"\([^()]*\bwhere\b[^()]*"
    if has(inline + r"\bxor\b"):
        return ("`XOR` is not in the subset — a node's `WHERE` joins "
                "comparisons with `AND` and `OR`, so write `(a AND NOT b) OR "
                "(NOT a AND b)` from comparisons that say each side")
    if has(inline + r"\bnot\s*\("):
        return ("`NOT` negates one membership, `NOT c.status IN [...]`, not "
                "a parenthesised condition — push it inward: `NOT (a OR b)` "
                "is `NOT a AND NOT b`, and the negation of `c.f <> 'x'` is "
                "the property map `{f: 'x'}`")
    if has(inline + r"(?<![<>!])=(?!=)"):
        return ("equality on a node is a property map, such as "
                "`(c:CLAIM {status: 'Active'})`; a node's `WHERE` is for "
                "what the map cannot say")
    if has(inline + r"\)"):
        return ("a node's `WHERE` compares its own fields by `<>`, `IN` or "
                "`NOT ... IN`, joined by `AND` and `OR`: `p.f <> 'x'`, "
                "`p.f IN ['x', 'y']` or `NOT p.f IN ['x', 'y']`")
    if has(r"\bwhere\b(?!\s+not\s*\()"):
        return ("the only condition after a path is `WHERE NOT` followed by "
                "a pattern; a test of one node goes inside the node, such as "
                "`(c:CLAIM WHERE c.status <> 'Active')`, and equality on a "
                "node is a property map, such as `(c:CLAIM {status: "
                "'Active'})`")
    if has(r"<-\[[^\]]*\]->") or has(r"(?<!<)-\[[^\]]*\]-(?!>)"):
        return ("an undirected edge is not in the subset — a reference is "
                "held by one end, so give the hop a direction: `-[:f]->` or "
                "`<-[:f]-`")
    if has(r"-->|<--|\)\s*--\s*\(") or has(r"\[\s*\]"):
        return ("an edge needs a type — the reference field it follows, "
                "such as `-[:extends]->`")
    if has(r"\(\s*\w*\s*:\s*\w+\s*:"):
        return ("a node takes one label — the one scheme its documents "
                "belong to; `(a:LIT|SOTA)` matches either")
    column = getattr(exc, "column", "?")
    return (f"cannot read this at column {column} (`{text.strip()}`) — "
            f"see the configuration reference for the pattern subset")
