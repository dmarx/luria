---
status: 'Proposed'
title: 'A field drawing from a sourced vocabulary is a relation to the documents its values spell'
version: 1
tags:
- config
date: '2026-12-07'
summary: >-
  With a vocabulary sourced from a scheme ([ADR-156](ADR-156.md)), each value of a field drawing from it is an edge to the document whose slug it is: the graph, the logic core and the config's consistency check read it as they read a reference, so a pattern can walk from an entry's tags up a hierarchy the terms declare among themselves. The value on disk stays a slug. Rejected: a hierarchies: section, an opt-in switch, rewriting values to codes, and rollups computed only in views.
influenced_by:
- ADR-156
---

# ADR-tmpiakau: A field drawing from a sourced vocabulary is a relation to the documents its values spell

## Context

[ADR-156](ADR-156.md) lets a vocabulary read its terms from a scheme's documents while
entries keep tagging by slug. It left one gap. A field drawing from such a
vocabulary was still only a vocabulary field: the graph (`edges.py`), the
logic core's `held/4`, patterns and chains read references and nothing
else. So the hierarchies a record wants over its terms could not be walked
from the entries tagged with them. Nucleation is the case: a topic taxonomy
(its `CLAIM-1835` and `CLAIM-1836`), and a super-line whose membership 92
entries carry by hand (its `ADR-164`).

## Decision

- **A field drawing from a sourced vocabulary is a relation to the
  documents its values spell.** `tags: [endosymbiosis]` is an edge
  `tags` to the TOPIC whose slug is `endosymbiosis`. The value on disk
  stays a slug.
- **One reading, three readers.** `vocabulary_source.py` says which fields
  are typed (`typed`), which documents a value spells (`codes`), and the
  schema facts that declare them (`relation_facts`). The graph, the logic
  core's facts and the config's consistency check all read these, so a
  pattern's hop over the field is validated and solved like a reference's
  ([DP-004](../principles.d/DP-004.md)).
- **A hierarchy is a reference plus a closure pattern**, both of which
  Luria already has. With `broader` declared on TOPIC,
  `(c:CLAIM)-[:tags]->(t:TOPIC)-[:broader*]->(p:TOPIC)` gives every
  ancestor of every claim's tags, though each claim carries only its own.
- **A value no document spells is no edge.** It is the closed field's
  finding, and the graph invents nothing.

## Alternatives rejected

- **A `hierarchies:` configuration section** naming a parent relation per
  scheme, with built-in ancestor and descendant queries. An outside review
  of nucleation proposed it. Each thing it would add is already a
  reference plus a variable-length pattern. The rest of what it offered,
  acyclicity and rollup views, can attach to those when a record needs
  them, rather than arriving as a second way to say the same relation.
- **Opt-in per field (`edge: true`).** The value already names a document
  once its vocabulary is sourced. A switch would make the same fact read
  as a relation in one field and a word in another.
- **Rewriting values to codes**, which is promotion as [ADR-124](ADR-124.md) built it.
  That costs a sweep of every entry, and [ADR-156](ADR-156.md) exists to avoid it.
- **Rollups in views only.** A membership only a template computes is
  invisible to the lint, chains and other views. Nucleation rejected that
  for its super-line (its `ADR-164`).

## Not done here

- Acyclicity of a hierarchy relation. A closure pattern already
  terminates on a cycle. Reporting one is a check to add when a record
  meets one.
- Membership that follows from a pattern written back as stored values (a
  super-line's threads giving its line). That is a repair over a pattern,
  and nucleation's `ADR-164` is its first case.
