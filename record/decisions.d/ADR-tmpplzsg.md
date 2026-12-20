---
status: Proposed
title: 'A source stores what its author asserted; every derived fact is computed by its reader'
version: 1
tags:
- architecture
- record
date: '2026-12-20'
issue: '#434'
summary: >-
  Proposed. The record's readers are the site and agents, and both run luria,
  so derived facts are computed when they're read, not written into sources.
  A source holds what its author stated. luria still normalizes what was
  written: it turns a bare code into a link, concretizes a temporary code and
  moves a misfiled status note. But it adds no fact the author didn't state.
  Every converse is read from the side that was stated, including symmetric
  relations, which today are stored on both documents. A pattern's matches
  are edges in the graph, not values in frontmatter. This is the source-side
  half of [ADR-149](ADR-149.md), which stops committing views. It rejects [#434](https://github.com/dmarx/luria/issues/434) (pattern
  memberships written by `link --fix`), and it rejects keeping the GitHub
  file browser as a reader every derived fact must reach.
---

# ADR-tmpplzsg: A source stores what its author asserted; every derived fact is computed by its reader

## Context

luria writes derived content to disk in two places:

- **Views in `docs/`.** `luria index` commits these on the default branch
  ([ADR-068](ADR-068.md)). [ADR-149](ADR-149.md) proposes that the site compute them in the browser
  instead and stop committing them by default.
- **Derived values in the sources.** `luria link --fix` writes the second
  side of a converse pair, and [#434](https://github.com/dmarx/luria/issues/434) would add each match of a `writes:`
  pattern. `luria repair` writes `created:` from a journal entry's path.

[ADR-149](ADR-149.md) covers the first. Nothing yet decides the second, and the two pull
in different directions. A view that is no longer committed loses nothing,
because it's computed from the sources. A derived value written into a
source is a second copy of a fact, and [DP-003](../principles.d/DP-003.md) says that copy drifts. [ADR-136](ADR-136.md)
measured how it drifts: a write that only `link --fix` makes piles up
wherever nobody runs `link --fix`. Nucleation carried 812 one-sided converse
pairs that way, and its CLAUDE.md tells agents not to run the fixer at all.

[ADR-137](ADR-137.md) already took the read-time route for directed pairs. Only the
primary side is stored, and every reader gets the derived side from
`relations.edges()`. Nucleation declares `derived:` on 30 of its 32 declared
relations. What still stores both sides is the symmetric case, where a
relation is its own converse. A frontmatter scan of nucleation (2026-12-20,
`383bdc68a`) finds 2,760 stored values for about 2,012 distinct edges across
`complements`, `rivals` and LIT's `compared_against`. About 750 of those
values are second copies. About 1,260 edges are stored on one side only, so
they're a `one-sided-relations` finding today.

Where a derived fact should live depends on who reads the record without
luria computing it for them. The owner's answer (2026-12-20): mostly the
site and agents. The site is built by luria. An agent working on a record
has the CLI. The reader that needs every fact spelled out in the file is
GitHub's file browser, and it is no longer one the record is shaped for.

## Decision

*Proposed.*

1. **A source holds what its author stated.** luria writes into a source in
   two cases only:
   - It puts what the author wrote into its canonical form. That covers a bare
     code linked ([ADR-005](ADR-005.md), [ADR-055](ADR-055.md)), a code split across a line rejoined, a
     note moved out of `status:`, a temporary code concretized, an old
     spelling upgraded, and a directed relation moved to its primary side
     ([ADR-137](ADR-137.md)).
   - It writes what the author asked it to write, as `luria relate` and
     `luria new` do.

   It adds no fact that the author did not state and that the record can
   compute.
2. **Every converse is computed, for symmetric pairs too.** A symmetric edge
   is held when either document states it, and every reader takes both
   directions from `relations.edges()`. The same holds for a pair that marks
   neither side `derived`. Three things follow:
   - `luria link --fix` stops completing converses.
   - A one-sided symmetric pair stops being a `one-sided-relations` finding.
   - `luria repair` drops the second copy of an edge stored on both sides,
     keeping the copy in the document whose code sorts first, so that each
     edge is stated once. That last point is load-bearing. With two copies,
     deleting the edge from one document leaves the other holding it, so a
     removal would silently do nothing ([DP-015](../principles.d/DP-015.md)). With one copy, removing it
     is one edit, and `luria relate` can say where that copy is.
3. **A pattern's matches are edges, not values.** A pattern can already be
   read as a field (`pattern_rules.edges`). Its matches join the exported
   graph as edges named for the pattern, so the site, views and chains read
   them. [#434](https://github.com/dmarx/luria/issues/434)'s `writes:` key, which stored them in frontmatter, is not
   adopted.
4. **An agent reads derived facts through luria.** The `CLAUDE.md`
   bootloader that `luria init` writes says that a document's file holds
   only what was stated, and names where the rest is: `luria export`'s
   database, and `luria index`, which still renders the views into the
   working tree when [ADR-149](ADR-149.md) stops committing them. This is already true for
   30 of nucleation's 32 relations, so it states the rule rather than
   introducing it.

## Alternatives considered

- **Keep writing derived values into sources (the status quo, and [#434](https://github.com/dmarx/luria/issues/434)).**
  Every reader, including one that only sees a raw file, then sees every
  fact. The cost is [ADR-136](ADR-136.md)'s: each write is a copy that only one command
  maintains, the copies drift wherever that command isn't run, and moving a
  write into `repair` spreads it across every branch's diff. It serves the
  GitHub file browser, which is the reader this decision stops designing for.
- **Run converse completion in `repair` instead of `link --fix`.** That is
  [ADR-136](ADR-136.md)'s remedy, and it would end the drift. But nucleation's first run
  would write about 1,260 values into old documents, and every new
  `complements` entry would touch the document it names from then on. It
  keeps a copy correct where the copy could simply not exist.
- **Keep both stored copies of a symmetric edge, read as a union.** This
  needs no migration. But a removal from one side is undone by the other,
  silently. Union reading is fine for edges stated once; an edge stated
  twice is what makes it unsafe.
- **Store a symmetric edge on a declared side, as `derived:` does for
  directed pairs.** A symmetric relation has no second field to mark, so
  "the side" would have to be a rule such as "the lower code" applied to
  every new edge. That would move authors' writes off the document they
  were editing. Drop-the-duplicate applies the rule only where there are two
  copies.

## Consequences

- **What an agent loses.** An agent that greps a source no longer sees a
  symmetric relation from the far side, or a pattern's membership. It has
  to read them through `luria export` or a rendered view. The bootloader's
  sentence is what tells it so. If one lookup through the export proves too
  slow in practice, the follow-up is a small read command, such as
  `luria show CODE` printing a document with every stored and derived edge.
  It would read the same graph, not add a second copy.
- **Nucleation's migration.** `luria repair` removes about 750 duplicate
  values once. The 1,260 one-sided findings disappear without a write.
  Everything else in nucleation's sources is unchanged.
- **`link --fix` loses its relation half**, and with it the reason [ADR-136](ADR-136.md)
  distinguishes the two commands. `--links-only` becomes the only mode.
  Deciding what is left of [ADR-136](ADR-136.md) belongs to the implementation.
- **`created:` is not yet settled.** `repair` writes it from the journal
  entry's path, which by point 1 is a derived fact. It stays until it's
  clear whether anything outside luria reads it. If nothing does, readers
  take it from the path and the repair is deleted.
- **Implementation order:**
  1. The union read and the dropped finding for symmetric pairs.
  2. The duplicate-dropping repair, fired on a copy of nucleation.
  3. Pattern edges in the export.
  4. The bootloader sentence.
  5. Removing converse completion from `link --fix`.

  None of these changes a config key, so a record isn't asked to change
  anything before the repair runs.
