---
status: Proposed
title: 'A plain field can be typed as a whole number, with a default and a range'
version: 1
tags:
- architecture
- mechanism
date: '2026-12-05'
summary: >-
  A plain field may declare `type: integer`, with an optional inclusive
  `min` and `max` and a `default`. The lint checks the value; an absent
  field is read as its default wherever a vocabulary's default is read
  (`Contract.reading`, the record page, a view's document), and the source is
  never touched ([ADR-076](ADR-076.md)). Malformed declarations are refused at load.
  Rejected: a vocabulary of numerals, and leaving the default to each
  template.
influenced_by:
- ADR-076
- ADR-130
---

# ADR-tmpt1bm2: A plain field can be typed as a whole number, with a default and a range

## Context

A project asked to order its backlog: a numeric priority on each lead,
0 to 100, with a fixed default for a lead nobody has ranked, so that a view
can list the most pressing readings or experiments. Luria had no type for
it. A vocabulary carries a default, but its values are names. A plain field
accepts any truthy value, has no default, and reads `0` as absent. A
template could sort on a raw field, but it would have to decide for itself
what an unwritten value means, and every template would decide separately
([DP-004](../principles.d/DP-004.md)). A typo such as `rank: 2O` would pass the lint.

## Decision

A plain field may declare `type: integer`. With it:

- `min` and `max`, both optional, bound the value inclusively.
- `default` is the value an absent field is read as. It is exclusive with
  `required`, as a vocabulary default is.
- The lint finds a value that is not a whole number (a boolean is not one,
  though Python counts `True` as 1), a value out of range, and a list.
- The default is applied wherever a vocabulary default already is:
  `Contract.reading` (so a condition sees it), the record page ("absent
  means `50`"), and a view's document attribute (so `sort(attribute=...)`
  orders by it).

`integer` is the only type. `many` is refused with it: a typed field holds
one value to order by.

## Alternatives rejected

- **A vocabulary of numerals** (`"0"` to `"100"`). It works with no new
  code. But it needs 101 declared terms, it compares the values as strings,
  and YAML reads an unquoted `50` as an int that the closed-set check would
  then have to coerce.
- **The default in each template** (`d.rank | default(50)`). No code, but
  it is the projection [DP-003](../principles.d/DP-003.md) warns against: each template restates the
  convention, and the lint cannot see it.

## Consequences

The configuration reference gains the four keys on its plain-field table.
A project can now sort its views on a number it declares once.
