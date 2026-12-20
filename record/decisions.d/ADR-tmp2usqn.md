---
status: 'Proposed'
title: "A pattern node's comparisons join by AND and OR"
version: 1
tags:
- record
- mechanism
date: '2026-12-20'
summary: >-
  A pattern node's inline `WHERE` takes comparisons of its own fields joined
  by `AND` and `OR`, with Cypher's precedence (`AND` binds tighter) and
  parentheses to group: `(r:LIT WHERE r.status IN retired AND NOT r.status
  IN citable)`. This replaces [ADR-135](ADR-135.md)'s one comparison per node. It is read
  into disjunctive normal form at parse. An `AND` lowers to literals side by
  side in the node's body, and an `OR` to a helper predicate with one rule
  per alternative, used positively, so every program stays stratified. A
  node, or one `OR` alternative of it, that can match no document is refused
  at load. `XOR` and `NOT (...)` over a condition stay out, refused with the
  rewrite. Rejected: `AND` alone, a path-level `WHERE`, and declaring a
  group for every combination.
influenced_by:
- ADR-135
- ADR-125
- ADR-129
- ADR-167
---

# ADR-tmp2usqn: A pattern node's comparisons join by AND and OR

## Context

[ADR-135](ADR-135.md) gave a pattern node one comparison of its own field: `<>`, `IN`
or `NOT ... IN`. It refused `AND`, `OR` and `XOR`, on the grounds that "the
map is the conjunction, and a disjunction is two patterns". [ADR-167](ADR-167.md) then
made the record declare what its statuses mean as groups (`citable`,
`retired`, `undecided`), and patterns read them (`r.status IN retired`).

That combination produced a case one comparison cannot say. dmarx/nucleation
gates its briefs, skills and view templates on citations of retired
entries. Its `retired` groups hold words that are settled and still citable
(QUESTION `Answered`, LEAD `Done`, LIT `Unavailable`). The gate wants
"retired, and not citable": membership in one group and not in another.
The property map holds equality only, so it is no conjunction for this.
The workarounds were to list the words by hand, which drifts from the
groups ([DP-003](../principles.d/DP-003.md)), or to declare a third group per scheme holding the
difference, a hand-maintained projection of two groups that already exist.

`OR` has the same shape. On one field it adds nothing over `IN` with more
words, or a group. Across two fields (`r.status IN retired OR r.kind IN
[...]`), "two patterns" turned out to be expensive for a reported pattern:
two warning classes, two `fail_on` entries, two baselines and two
`pattern-ok:` names for one rule.

## Decision

**A node's `WHERE` joins comparisons of its own fields with `AND` and
`OR`:**

```
(r:LIT WHERE r.status IN retired AND NOT r.status IN citable)
(c:CLAIM WHERE c.status IN retired OR c.kind IN ['disputed'])
(c:CLAIM WHERE (c.status <> 'Active' OR c.kind IN ['x']) AND NOT c.status IN ['Rejected'])
```

This is Cypher's inline node predicate, with Cypher's precedence: `AND`
binds tighter than `OR`, and parentheses group. Every comparison still
names the node it sits in, so a condition never leaves its node. That
locality is what [ADR-125](ADR-125.md) and [ADR-135](ADR-135.md) protected, and it holds.

### How it is read

The parser multiplies the condition out into disjunctive normal form:
alternatives, any one of which may hold, each a run of comparisons that
must all hold (`patterns.Node.where`). Group names resolve in every
alternative, in the node's own scheme. A condition that multiplies out past
64 alternatives is refused, pointing at a group, which names the words
once.

### How it lowers

- **One alternative** (no `OR`): its comparisons are literals side by side
  in the node's body, exactly as [ADR-135](ADR-135.md)'s single comparison was.
- **Several**: a helper predicate over the node, with one rule per
  alternative. The node's body uses it positively.

Either way negation stays over facts only. So the lowering adds no
recursion through negation, and every program stays stratified with one
answer set ([ADR-127](ADR-127.md)). Inside a `WHERE NOT`, the helper lands in that
negation's rule like any other literal.

### What cannot match is refused

A node alternative is refused at load when some `IN` test in it has every
word excluded by a `<>` or `NOT ... IN` test of the same field in it. An
example is `IN settled AND NOT IN citable` where every settled word is
citable. A pattern that cannot match reads exactly like a clean record
([DP-015](../principles.d/DP-015.md)). This applies to one dead alternative beside live ones too: it
reads as a rule that is checked, and is not. Two `IN` tests with nothing in
common are not refused, because a list field may hold a word of each.

### What stays out

Each is refused by name, with the rewrite:

- **`XOR`.** It is `(a AND NOT b) OR (NOT a AND b)` from comparisons that
  say each side.
- **`NOT (...)` over a parenthesised condition.** `NOT` negates one
  membership. Pushed inward, `NOT (a OR b)` is `NOT a AND NOT b`, and the
  negation of `c.f <> 'x'` is the property map `{f: 'x'}`.
- **A comparison naming another node.** That condition is a hop, as
  [ADR-135](ADR-135.md) held.

## Alternatives considered

- **`AND` alone.** It was the first design, because only `AND` had a case.
  It lost because "a disjunction is two patterns" costs a reported pattern
  two classes, two baselines and two acknowledgement names. The precedence
  and lowering that `OR` needs are a small part of what `AND` already
  built. [DP-tmplubjg](../principles.d/DP-tmplubjg.md) states the general point: the case decides which
  construct the language takes on, and the construct is then built whole.
- **A path-level `WHERE` with `AND`/`OR` over any node.** This is still a
  general predicate language that joins nodes, which [ADR-135](ADR-135.md) rejected for
  reasons this decision leaves intact.
- **A group for every combination** (`withdrawn`: `retired` minus
  `citable`). It needs no grammar, but it is a hand-maintained projection
  of two declared groups and drifts when either changes ([DP-003](../principles.d/DP-003.md)).
- **Status quo.** Words listed by hand in the pattern. Nucleation's first
  version did this, and it named a word (`Retracted`) in none of its
  vocabularies and missed one (LEAD `Dropped`) its `retired` group holds.

## Consequences

- **[ADR-135](ADR-135.md)'s "one comparison" is revised in place** to point here, and
  [ADR-129](ADR-129.md)'s list of what the subset admits names this decision. The
  grammar's header asks for the grammar, the lowering and the decision to
  change together.
- **`patterns.Node`** carries `where` (the alternatives) instead of one
  `test`. `Node.tests` is every comparison across them, which is what the
  field checks and the fact-family choice read.
- **Nucleation's gate can read its groups.** `retired_in_working_document`
  can match `r.status IN retired AND NOT r.status IN citable` once it moves
  to a release with this. That settles the conflict its review raised
  between the gate and the words nucleation's record holds settled and
  still citable.
