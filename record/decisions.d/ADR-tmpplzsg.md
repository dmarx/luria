---
status: Proposed
title: 'luria owns how a converse is represented: each relation stores one side or both, as the record chooses, and a derived side is a fact luria computes into its fact stores'
version: 1
tags:
- architecture
- record
date: '2026-12-20'
issue: '#434'
summary: >-
  Proposed. How a relation's converse is represented is luria's to control and
  the record's to choose, per relation. In the *stated* representation, one
  side is written and luria computes the other. In the *completed*
  representation, both sides are written and luria keeps them in step. The
  choice already exists for directed pairs (`derived:`); this extends it to
  symmetric relations, where a stated edge is held once, on either document.
  A derived side is a fact like any other luria computes. It is kept with the
  record's other computed facts, in the fact cache, and it is a row in
  `luria export`, and through it in mantle's Parquet. It is not a value in
  frontmatter. Nucleation chooses stated for every relation. A pattern's
  matches are also exported edges, and [#434](https://github.com/dmarx/luria/issues/434)'s `writes:` is not adopted.
---

# ADR-tmpplzsg: luria owns how a converse is represented: each relation stores one side or both, as the record chooses, and a derived side is a fact luria computes into its fact stores

## Context

A declared relation has two readings: `extends` and `extended_by`, or
`complements` read from either end. Whether both readings are written into
sources is a question of representation, not of what the record asserts.
The edge is the same edge whichever document holds it.

luria answers that question in two different ways today:

- **Directed pairs: the record chooses.** `derived: converse` (or `field`)
  marks one side as computed ([ADR-137](ADR-137.md)). Only the primary side is written.
  `luria repair` moves an entry written on the derived side to the primary
  side, and every reader inside luria gets the derived side from `held/4`
  (`luria/logic/relations.lp`). A pair that marks neither side stores both,
  and `luria link --fix` completes them. Nucleation marks 30 of its 32
  relations `derived`.
- **Symmetric relations: no choice.** A self-converse relation "never" marks
  a side, because it is both of its own sides. So it is always stored on
  both documents. `link --fix` completes it, and a one-sided pair is a
  `one-sided-relations` finding.

On nucleation (`luria lint`, 2026-12-24) the second case is the record's
largest standing finding: 1,259 symmetric or undirected relations held by
one side only. That is the drift [ADR-136](ADR-136.md) measured, of a copy that only
`link --fix` writes, in a record whose agents are told not to run it. A
frontmatter scan (2026-12-20, `383bdc68a`) found about 750 edges stored on
both sides across `complements`, `rivals` and LIT's `compared_against`. Each
of those is a removal that one edit cannot make: deleting the edge from one
document leaves the other still holding it ([DP-015](../principles.d/DP-015.md)).

A derived side is also not a fact any reader outside luria can see. luria
computes it in the relations solve, which the fact cache keeps
(`fact_cache.corpus_memo`), but the export does not carry it. In
nucleation's export (2026-12-24), `extends` has 524 rows in `edges`, while
`extended_by` has none, in `edges` or in `fields`. So mantle, a SQL query,
or an agent reading the database has to know which fields are converses and
invert them itself. That is a second implementation of `held/4`, which
[DP-004](../principles.d/DP-004.md) rules out.

The owner, 2026-12-24:

> I think luria should own converse *representation*. whether or not
> converses should be implicit and only defined on one side or completed
> and persisted to both should be something the user can choose and luria
> can control. my preferred representation for Nucleation is to have
> converses only stored on one side of the relationship and have the
> converse relations derived side computed by luria as a fact which in
> Nucleation lives in the fact representations luria builds, i.e. the fact
> cache files and the searchable data exports (parquet, SQLite, ... )

## Decision

*Proposed.*

1. **luria owns how a converse is represented, and the record chooses the
   representation per relation.** There are two representations:
   - **Stated.** One side is written, and luria computes the other.
     `luria repair` keeps sources in this shape. It moves an entry from the
     derived side to the stated side, and it drops a copy that the stated
     side already holds. A one-sided pair is the intended shape, so it is
     not a finding.
   - **Completed.** Both sides are written, and luria keeps them in step:
     `link --fix` completes a pair, and a one-sided pair is a finding, as
     today. Which command does the completing is [ADR-136](ADR-136.md)'s question and
     is not reopened here.

   For a directed pair, `derived:` already makes the choice: naming a side
   chooses stated, and naming neither chooses completed. This decision
   extends the same choice to symmetric relations.

2. **A symmetric relation can be stated.** The relation declares it as
   `derived: either`. The name is the implementation's to settle; what
   matters is that the choice is declared on the relation and that both
   representations are available. A stated symmetric edge is held once, on
   whichever document the author wrote it in. It is read in both directions
   through `held/4`, as a directed derived side is. Where both documents
   hold it, `luria repair` keeps the copy in the document whose code sorts
   first and drops the other. So every edge is written once, removing an
   edge is one edit, and `luria relate` can say which file holds it.

   Unmarked symmetric relations stay completed, so no record changes until
   it opts in ([DP-014](../principles.d/DP-014.md)).

3. **A derived side is a fact, and luria keeps it with its other facts.**
   - **The fact cache.** The relations solve is a whole-record fact, kept
     by `fact_cache.corpus_memo` under a digest of everything it reads. A
     per-file entry cannot hold a derived side, because the derived side
     depends on another document. That is why the solve, not the scan,
     holds it.
   - **The export.** Each derived edge is a row of `edges` under its
     converse's name (`extended_by`). Its `because` column names the
     stated edge it is read from, and a new `stated` column tells the two
     kinds of row apart: `1` for a written edge, `0` for a derived one. A
     symmetric edge exports both directions, and only the written one has
     `stated = 1`. So a reader of the database, mantle's Parquet included,
     takes every converse from luria's computation, without re-deriving
     it.
   - **Not frontmatter.** In the stated representation, luria never writes
     a derived side into a source.

4. **A pattern's matches are facts of the same kind.** They join the
   export's `edges` as rows named for the pattern, with `stated = 0`.
   [#434](https://github.com/dmarx/luria/issues/434)'s `writes:` key, which would have stored them in frontmatter,
   is not adopted. Unlike a converse, a pattern match is never written by
   an author, so there is no representation to choose.

5. **A record that uses stated relations tells its agents where the derived
   side is.** A source no longer shows a stated relation from the far side,
   so an agent that greps sources has to read the derived side from the
   export. The record's agent bootloader says so. In this repository that
   is a passage that mantle composes into CLAUDE.md ([ADR-172](ADR-172.md)), and the
   same applies to nucleation once its briefs are composed. luria writes no
   bootloader of its own ([ADR-171](ADR-171.md)).

## Alternatives considered

- **Stated everywhere, with no choice (this proposal's first draft).** That
  drops completion entirely. But a record read mainly on GitHub, where a
  file is the only view, is better served by completed relations. Choosing
  for it would take away a representation it had a reason to use. The owner
  asked for the choice.
- **Completed everywhere, kept in step by `repair` ([ADR-136](ADR-136.md)'s remedy).**
  That ends the drift, but nucleation's first run would write about 1,260
  values into old documents, and every new `complements` entry would touch
  the document it names. It keeps a copy correct for a record that has
  chosen not to want the copy.
- **Stated symmetric edges, but keeping both existing copies and reading
  them as a union.** That needs no migration. But a removal from one side is
  silently undone by the other. Union reading is safe for an edge written
  once; an edge written twice is what makes it unsafe.
- **A fixed side for every symmetric edge (always the lower code).** That
  would move authors' writes off the document they were editing. Dropping
  the duplicate applies the rule only where there are two copies.
- **Leave the derived side out of the export and let readers invert the
  fields.** This is the status quo. Every reader then re-implements
  `held/4`, and the converse labels and directions luria declares stop at
  luria's edge.

## Consequences

- **Nucleation's migration.** It sets `derived: either` on `complements`,
  `rivals` and `compared_against`. `luria repair` drops the roughly 750
  second copies once. The 1,259 one-sided findings disappear without a
  write. Nothing else in nucleation's sources changes.
- **The export grows** by one row per derived edge and gains a `stated`
  column. A query that counted the `edges` table as "what was written" must
  add `WHERE stated = 1`. That is a breaking change to the export's shape,
  for the changelog. mantle's graph Parquet takes the new rows, and its
  backlinks can read the converse's own label instead of inverting.
- **[ADR-173](ADR-173.md)'s example holds as revised.** It cites converse
  representation as luria's to standardize, which is this decision.
- **`created:` is not yet settled.** `repair` writes it from the journal
  entry's path, which is a derived fact. It stays until it's clear whether
  anything outside luria reads it. If nothing does, it becomes an export
  fact like the others.
- **Implementation order:**
  1. Derived edges and the `stated` column in the export.
  2. `derived: either` in the loader, the union read and the dropped finding
     for a stated symmetric relation.
  3. The duplicate-dropping repair, fired on a copy of nucleation.
  4. Pattern edges in the export.
  5. Nucleation's opt-in and its bootloader passage.

  Each step leaves a record that does not opt in unchanged, except for the
  export's new rows in step 1.
