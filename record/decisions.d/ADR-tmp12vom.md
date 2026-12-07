---
status: 'Proposed'
title: "A vocabulary may read its terms from a scheme's documents, keeping its values as slugs"
version: 1
tags:
- config
date: '2026-12-07'
summary: >-
  vocabularies.<name>.source names a scheme whose documents are the vocabulary's terms, spelled by their slug and resolved at load into the table every consumer already reads. promote_vocabulary takes keep_values: true to file the documents and switch the vocabulary to them without rewriting a single entry. Rejected: promotion to references as the only route, terms that carry relations, and lazy resolution.
influenced_by:
- ADR-124
---

# ADR-tmp12vom: A vocabulary may read its terms from a scheme's documents, keeping its values as slugs

## Context

A vocabulary is a shorthand for a tiny scheme. [ADR-124](ADR-124.md) settled that a
vocabulary needing to say more, such as standing, history, relations or a
place in a hierarchy, is promoted to a scheme rather than enriched.
Promotion as built did that by rewriting every value to a typed reference
(`runtime` became `AREA-runtime`). Every tagged entry changed, and so did
every template reading the value, every `each:` view over the vocabulary,
and every derivation such as `'{tags[0]}'`.

Nucleation, whose `topics`, `lines` and `works` are the vocabularies now
needing to say more, asked for the other route (its `LEAD-383`): keep the
values as bare slugs and let the vocabulary's terms be read from the
documents.

## Decision

- **`vocabularies.<name>.source`** names a scheme, as `source: TOPIC` or
  `{scheme: TOPIC, key: slug, label: title, blurb: summary}` (those are
  the defaults). The terms are that scheme's documents, one per document,
  spelled by `key`, in the scheme's order: numbered documents first, then
  those under a temporary code. A term filed in the same contribution as
  its first use is therefore already a term.
- **Resolved at load** (`vocabulary_source.py`) into the same table a
  declared vocabulary produces, with each term's `code` added. A closed
  field, `each:`, an `axis` and templates read the terms unchanged.
- **A retired document is still a term.** Retirement is by status, and
  entries tagged with the term before stay valid.
- **What cannot be read is refused at load**: a document without the key,
  two documents with one key, a scheme that is not declared, or `terms`
  and `source` together. Reading fewer terms would turn every use of the
  missing one into a finding, or point a term at the wrong document
  ([DP-001](../principles.d/DP-001.md)).
- **`promote_vocabulary` takes `keep_values: true`**: it files the
  documents and then points the vocabulary at them, changing no field,
  entry or view. A value an alias cannot spell is refused there, since the
  document's slug must be the value as written.

## Alternatives rejected

- **Only promotion to references.** It works, but its cost is a sweep of
  every entry and template, paid before the record gains anything. That
  cost is why Nucleation had not promoted.
- **Terms that carry relations (`parent:` on a vocabulary term).**
  [ADR-124](ADR-124.md) already rejected enriching the shorthand. A sourced vocabulary
  keeps the shorthand thin and puts the richness in documents.
- **Resolving lazily, on first read of a vocabulary.** Every consumer would
  have to know a vocabulary might be deferred. Resolving at load keeps one
  table for all of them ([DP-004](../principles.d/DP-004.md)).

## Not done here

A field drawing from a sourced vocabulary is still a vocabulary field, not
a reference, so its values are not typed edges in the graph that patterns,
chains and `edges.py` read. Making them edges is the next step for
hierarchies over terms (a `broader*` pattern from an entry's tags), and is
left to its own decision.
