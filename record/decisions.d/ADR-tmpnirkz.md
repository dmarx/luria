---
status: Proposed
title: 'Schemes allocate at merge unless they say otherwise'
version: 1
tags:
- mechanism
- process
date: '2027-01-01'
influenced_by:
- ADR-049
- DP-010
- DP-015
summary: >-
  A scheme that names no `allocate:` now files under a temporary code, and
  `luria concretize` numbers it where merges serialize; `allocate: filing`
  keeps numbering on the spot. The generate action fails a default-branch run
  that finds a temporary code even when it was not asked to concretize, so a
  record whose workflow never numbers hears about it. Rejected: leaving
  `filing` the default, which makes every record collide once before it opts
  in; and having `luria init` write `allocate: merge`, which helps only new
  records and only the schemes the scaffold declares.
---

# ADR-tmpnirkz: Schemes allocate at merge unless they say otherwise

## Context

[ADR-049](ADR-049.md) added temporary codes and left `filing` the default, so that a
project would opt in "the day concurrency becomes real". In practice that day
is learnt of from a collision. mantle ran five numbered schemes on the
default, with a workflow that already passed `concretize: "true"`. On
2026-12-31 a pull request there took [ADR-033](ADR-033.md) and [ADR-034](ADR-034.md) by filing, `main`
took the same two numbers for other decisions while it was open, and the next
merge conflicted on both files and on every file citing them.

The setting was the cause and nothing pointed at it: `luria new` printed a
number, as it always had.

## Decision

**`allocate` defaults to `merge`.** A scheme numbers at filing only when it
says `allocate: filing`.

**The generate action checks for temporary codes on every default-branch
run.** It already ran `luria concretize --check` after concretizing. Now it
runs without that too, because a workflow that leaves `concretize` false was
harmless under the old default and would collect temporary codes without a
word under this one ([DP-015](../principles.d/DP-015.md)).

**`luria promote` still numbers the documents it writes.** It fills a scheme
that did not exist, in the vocabulary's order, so no other branch can claim
those numbers, and concretizing would lose the order.

## Alternatives considered

- **Keep `filing`.** It suits one writer on one branch, and costs everyone
  else a collision to find out. The failure of the other default is milder: a
  single writer sees a temporary code and either runs `luria concretize` or
  sets one key.
- **Write `allocate: merge` in the scaffold and leave the default.** It
  reaches new records only, and only the schemes the scaffold declares. A
  scheme added later by hand is back on `filing`.
- **Turn `concretize` on by default in the action.** The action also runs on
  pull requests, and concretizing there makes the claim temporary codes exist
  to avoid. An explicit input with a check behind it is safer.

## Consequences

This is a breaking change for a record with a scheme that names no mode:
`luria new` prints a temporary code there. Documents already numbered are
untouched. A record whose default-branch workflow does not concretize has to
pass `concretize: "true"`, or set `allocate: filing` on its schemes; the
scaffolded workflow has passed it all along.
