---
status: Proposed
title: 'An edge is stated once; its reverse is presented, never stored'
version: 1
tags:
- architecture
- record
date: '2026-12-20'
issue: '#434'
summary: >-
  Proposed. A relation's converse is a reading of the same edge, so it's a
  question of presentation, not of what the record holds. A source states
  each edge once, on whichever document the author wrote it. luria doesn't
  complete the converse into the other document, it doesn't report a
  one-sided pair, and `repair` drops a second copy of an edge stored on both
  sides. Every reader gets the reverse by querying: luria through `held/4`,
  the export and mantle's data by the edge's target. Nothing stores the
  derived side, neither the sources nor the export nor the Parquet. Which
  back references a surface shows is the publisher's to configure. The web
  page lists them by the converse's label. A markdown file shows the ones
  its publication names. A record that wants raw files to show both sides
  can opt a relation into completion. [#434](https://github.com/dmarx/luria/issues/434)'s pattern memberships in frontmatter
  are not adopted, for the same reason.
---

# ADR-tmpplzsg: An edge is stated once; its reverse is presented, never stored

## Context

A declared relation has two readings: `extends` and `extended_by`, or
`complements` read from either end. Both name one edge. The question this
decides is whether the second reading is ever written down.

Today luria answers that question one way for directed pairs and another
for symmetric ones:

- **Directed pairs.** A side marked `derived:` is never written
  ([ADR-137](ADR-137.md)). Readers inside luria get it from `held/4`
  (`luria/logic/relations.lp`), and `repair` moves an entry written on the
  derived side to the primary side. A pair that marks neither side stores
  both, completed by `luria link --fix`. Nucleation marks 30 of its 32
  relations `derived`.
- **Symmetric relations.** These are always stored on both documents,
  completed by `link --fix`. A one-sided pair is a finding: nucleation's lint
  (2026-12-24) reports 1,259 of them. A frontmatter scan (2026-12-20,
  `383bdc68a`) found about 750 edges stored on both sides. Each of those is
  a removal that one edit can't make, because deleting the edge from one
  document leaves the other still holding it ([DP-015](../principles.d/DP-015.md)).

Completing the second side made sense when the files were the surface, and
someone reading a document on GitHub saw only what it held. Neither of
luria's current surfaces needs it:

- **The export and mantle's data already answer the reverse by query.**
  The export's `edges` table holds each edge once: source, relation,
  target. In nucleation's export (2026-12-24), `extends` has 524 rows and
  `extended_by` has none, and "what extends X" is `WHERE target = X`.
  mantle's `graph.edges.parquet` keeps the stated edges only; its graph
  views read a relation from either side through one query (`held`), using
  each reference's converse from `record-meta.json`. Its `links.parquet`
  holds every edge from both ends, computed at build time ("no source
  stores them").
- **The web page already shows back references.** Every mantle document
  page lists them under "Linked from".
- **Markdown is where a back reference has to be asked for.** A file mantle
  writes ([MA-ADR-025](https://github.com/dmarx/mantle/blob/main/record/decisions.d/ADR-025.md)) shows only what its publication lays out. Completion was
  how a record got a back reference into a file. Now it's a choice about
  the file.

The owner, 2026-12-24: "derived converses are really more of a presentation
thing than a representation thing … as long as directed relationships are
queryable in reverse, than this is a question of presentation … we
shouldn't need to store this even in the parquet or sql, right?"

## Decision

*Proposed.*

1. **An edge is stated once, on the document its author wrote it in.** The
   other reading is never written, by any command, for a directed pair or a
   symmetric one:
   - `luria link --fix` doesn't complete converses.
   - A one-sided pair, directed or symmetric, isn't a finding: it is the
     intended shape. The `one-sided-relations` and `undirected-relations`
     findings retire.
   - `luria repair` keeps sources in this shape. It moves an entry from a
     `derived` side to the primary side, as today. Where an edge is stored
     on both documents, it keeps the copy in the document whose code sorts
     first and drops the other. That makes removing an edge one edit, and
     `luria relate` can say which file holds it.

2. **Every reader gets the reverse by querying; nothing stores it.**
   - luria reads both directions through `held/4`, as it does today for
     directed pairs.
   - The export holds stated edges only, and a reverse lookup queries the
     target. Its `edges` table gains an index on `target`, so that lookup
     doesn't scan the table.
   - mantle's data holds stated edges only, as it already does. Its
     both-ends `links` rows are computed at build time, not stored in the
     record.
   - The converse's name and label are configuration that every reader
     already gets (`record-meta.json` from luria's config), not data.

3. **Which back references a surface shows is the publisher's to configure.**
   This part is mantle's:
   - **The web page** lists a document's back references by relation,
     under the converse's own label ("Extended by"), not as one flat list.
     That needs `converse_label` in `record-meta.json`, which carries only
     the converse's field name today.
   - **A markdown file** shows the back references its publication names,
     per file or per scheme, in `views.yaml`. The publication, not the
     sources, decides what each file shows, and luria's sources don't change
     with it.

4. **A record that wants raw files to show both sides opts in, per
   relation.** For a relation that declares completion (`complete: true`;
   the implementation can pick the name), `link --fix` writes the second
   side and a one-sided pair is a finding, as today. This is for a record
   whose readers open the files themselves. It is not the default, because
   it keeps a second copy, and [ADR-136](ADR-136.md) measured how that copy drifts
   wherever nobody runs `link --fix`.

5. **A pattern's matches are a query too.** mantle already compiles a
   pattern into SQL over the stated edges (`graph_sql.py`), and luria
   computes the matches in its own solve. [#434](https://github.com/dmarx/luria/issues/434)'s `writes:` key, which
   would have stored them in frontmatter, is not adopted.

## Alternatives considered

- **Let the record choose, per relation, between stating once and
  completing, with the derived side exported as rows (this proposal's
  second draft).** A derived row in the export is a copy of a query result,
  since `WHERE target = X` already answers the question. So is a `stated`
  column to tell the rows apart. Storing the reverse anywhere has the same
  drift problem as storing it in frontmatter, one layer down ([DP-003](../principles.d/DP-003.md)).
  The choice that remains is point 4's opt-in.
- **State once, with no opt-in to completion (the first draft).** That
  would take away the one reason left to write both sides: a record read as
  raw files. Point 4 keeps it, as a declared exception.
- **Keep completing by default, moved to `repair` ([ADR-136](ADR-136.md)'s remedy).**
  That ends the drift, but nucleation's first run would write about 1,260
  values into old documents, and every new `complements` entry would touch
  the document it names. It keeps a copy correct where no surface needs the
  copy.
- **Keep both stored copies of a symmetric edge, read as a union.** That
  needs no migration. But a removal from one side is silently undone by the
  other.
- **A fixed side for every symmetric edge (always the lower code).** That
  would move authors' writes off the document they were editing. Dropping
  the duplicate applies the rule only where there are two copies.

## Consequences

- **Breaking, for 3.0.** `link --fix` stops completing converses unless a
  relation opts in, and two findings retire. A record that relied on
  completion either declares `complete:` on the relation or lets its
  surfaces show the back reference instead.
- **Nucleation's migration.** `luria repair` drops the roughly 750 second
  copies once. The 1,259 one-sided findings disappear without a write.
  Nothing else in its sources changes. Its agents read back references from
  the export or the site. Its bootloader says so, in a passage once its
  briefs are composed ([ADR-172](ADR-172.md)). luria writes no bootloader of its own
  ([ADR-171](ADR-171.md)).
- **mantle's share** is point 3. The page's back references go under the
  converse's label, and markdown back references become a publication
  setting. Neither waits on luria, except for `converse_label` reaching
  `record-meta.json`, which is mantle's own reader of luria's config.
- **[ADR-173](ADR-173.md)'s example holds as revised.** Its example of luria
  standardizing how a source represents a fact is now `repair` normalizing
  relation entries, not completing converses.
- **`created:` is not yet settled.** `repair` writes it from the journal
  entry's path. By this decision's rule that is a presented fact, not a
  stated one, so it is removed once it's clear nothing outside luria reads
  the field.
- **Implementation order:**
  1. The union read and the retired findings, for symmetric relations too.
  2. The duplicate-dropping repair, fired on a copy of nucleation.
  3. The `complete:` opt-in, and `link --fix` completing only those
     relations.
  4. The `target` index in the export.
  5. In mantle: `converse_label` in record-meta, then labelled back
     references on the page, then markdown back references in the
     publication.
