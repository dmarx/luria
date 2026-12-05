---
status: Proposed
title: 'Relations and repeated fields are declared once, in a registry expanded into the schemes at load'
version: 1
tags:
- config
- architecture
date: '2026-12-05'
issue: '#423'
summary: >-
  A top-level `relations:` table declares a relation once, with both ends,
  and `fields:` declares a field table once, for schemes to take with
  `use:`. Both are expanded into the per-scheme tables at load, so nothing
  downstream changes. A scheme may still declare a registered field, but
  only to narrow it. `luria upgrade relation-registry` writes the tables
  from a per-scheme config, and writes nothing unless the result loads to
  the same declarations. Rejected: YAML anchors, which repeat text and
  check nothing; a new runtime model for relations; and a registry that
  would replace per-scheme declarations outright.
influenced_by:
- ADR-047
---

# ADR-tmp4mhl8: Relations and repeated fields are declared once, in a registry expanded into the schemes at load

## Context

A reference is declared per scheme, and so is its converse, on every
target. Nucleation's `luria.yaml` ran to 3,209 lines on sixteen schemes,
with 198 field and reference declarations. 35 of them were word-for-word
copies.

The copies had drifted. `superseded_by` named its converse on five schemes
and not on eleven, and `bears_on` named it on four and not on two. Every
declaration was valid on its own, so nothing could see the drift until
`divergent-relations` compared them ([#424](https://github.com/dmarx/luria/issues/424)). That check reports drift; it
does not stop it. A relation declared in one place cannot drift at all
([DP-003](../principles.d/DP-003.md)).

## Decision

- **`relations:`** maps a name to one relation: its `field`, its
  `converse`, which side is `derived`, the forward side's properties, and
  `between`, each source scheme mapped to its targets
  (`RegisteredRelation` in `config.py`). Luria writes the forward
  declaration on every source. It writes the converse on every target,
  naming every source that points there. A target in a remote's namespace
  takes no converse, as a per-scheme declaration already allows.
- **`fields:`** maps a field name to a field table. A scheme takes it with
  `use: [name]`, and the scheme's own table for that field, if any, is
  laid over it key by key.
- **Expansion happens at load** (`registry.py`), before anything reads a
  scheme. `Scheme`, `Reference` and everything downstream are unchanged.
  So is a config without the tables.
- **A scheme's own declaration of a registered field may narrow it**:
  `required`, `required_when`, `forbidden_when`, `label` and `blurb`.
  Restating a key with the same value is accepted. Giving it a different
  value is refused at load. Two relations may not put the same field on
  one scheme.
- **`luria upgrade relation-registry`** writes the tables from a per-scheme
  config:
  - It groups the primary declarations of each field by what the relation
    is: converse, direction, cardinality, explanation, invariant.
    `required` is not part of that, since a scheme can say it by
    narrowing.
  - It checks that the converse is declared alike on every target.
  - It keeps whatever differs as a narrowing on its scheme, and moves a
    field table repeated word for word under `fields:`.
  - It writes only if the rewritten text loads to the same declarations,
    scheme by scheme, as the original did.
  - It prints every comment it could not keep, and every field it left
    per scheme, and why.

## Alternatives considered

- **YAML anchors and merge keys.** These need no luria change, since the
  config is read with `yaml.safe_load`. But an anchor is reuse of text: it
  declares no relation, so a converse can still be left off a target, and
  nothing reports it.
- **A new runtime model**, with relations as objects the checkers read
  instead of per-scheme `Reference`s. Every checker, view and template
  reads per-scheme declarations today, so this would touch all of them for
  no gain in what can be said. Expanding at load gives the same guarantee
  at the one point where the config is read ([DP-004](../principles.d/DP-004.md)).
- **Requiring the registry**, so that a reference used on more than one
  scheme must be registered. That would break every existing config. A
  relation used on one scheme gains nothing from it.
- **Letting a scheme's declaration override anything.** Then a registered
  relation could quietly become two relations again, which is the drift
  this exists to prevent.

## Consequences

- A registered relation reads the same everywhere it is declared, by
  construction. `divergent-relations` still covers per-scheme declarations.
- The configuration reference gains the two tables, and the record
  description reads the expanded schemes, as before.
- First application: the upgrade fired on Nucleation's config, 3,209
  lines to 2,268, with 31 relations and 5 shared fields registered. The
  result loaded to the same declarations, and no comment was lost (see
  the devlog of 2026-12-05).
