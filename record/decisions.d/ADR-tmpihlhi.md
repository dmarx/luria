---
status: Active
title: 'Publications: the views a record renders are declared in publication files, each run on its own'
version: 1
tags:
- record
- mechanism
- views
date: '2026-12-23'
summary: >-
  `luria.yaml` keeps what the record is, and the addresses its documents
  render at, since source links are computed from them ([ADR-055](ADR-055.md)). What is
  rendered from the record moves to publication files listed under
  `publications:`. Each one names the built-in renderers it runs (scheme
  indexes, books, chains, reports, the record description, README regions),
  declares its own `views:` in today's grammar with its own pin lock, and
  either writes into the tree (committed) or under a build directory of its
  own (not committed). `luria index --publication NAME` renders one
  publication; with no option it renders every committed one. The lint reads
  the union of the committed publications' outputs, so a view is never
  mistaken for a source. `luria concretize` no longer renders anything. A
  config with no `publications:` behaves as today, read as one implicit
  publication, and `luria upgrade publications` moves its `views:` into a
  file. Rejected: a second config passed with `--config`, publications
  inline in luria.yaml, and moving the scheme addresses too.
influenced_by:
- ADR-021
- ADR-055
- ADR-068
- ADR-098
- ADR-130
- ADR-149
---

# ADR-tmpihlhi: Publications: the views a record renders are declared in publication files, each run on its own

## Context

A record's configuration does two jobs. It says what the record is: its
schemes, fields, relations, journals and fragments. It also says what is
rendered from it: the `views:` of [ADR-130](ADR-130.md), pattern pages, chain documents,
the status reports, the record description and the README regions, all
written by one `luria index` run over one list of outputs
(`adr_index.outputs`).

The two have come apart in practice. nucleation, the largest record built
on luria, now publishes through mantle, which reads the sources through
`luria export` and renders its own views in the browser ([ADR-148](ADR-148.md), [ADR-149](ADR-149.md)).
On 2026-12-23 its owner stopped running `luria index` in CI, but the
eleven views its luria.yaml declares, and the scheme indexes and books,
are still configuration: the lint treats their outputs as generated,
`luria link --fix` renders all of them in memory to repair anchors, and
`luria concretize` ends by running `luria index` (concretize.py), so CI
still rewrote every view whenever it numbered something. The owner's
request, the same day: "move those views out of luria.yaml and into some
sort of publication manifest that we can run independently, so e.g. we
could have different views/combinations configured by different
publication manifests."

Three facts constrain where the line falls.

- **Source links depend on render addresses.** `link_base` computes a link
  target from where the prose renders: a scheme's `output`, its `render`
  mode, a document scheme's `cite: view`, a journal's `output`, a
  fragment's target ([ADR-055](ADR-055.md)). A target that changed with the publication
  being run would make `luria repair` rewrite the sources differently on
  each run, and [ADR-068](ADR-068.md) already forbids state that depends on where a
  command ran.
- **The lint must know every committed view.** `is_generated` keeps view
  outputs out of the reference scan; the read/write boundary ([ADR-021](ADR-021.md))
  exempts view directories from the docs-index check and sweeps them for
  hand-written files. An output the lint cannot see is linted as a source
  and gets findings it cannot fix.
- **"Manifest" is taken.** [ADR-148](ADR-148.md) and [ADR-149](ADR-149.md) use it for the data luria
  writes for mantle. The user-written file needs another name.

## Decision

1. **luria.yaml keeps the record and its addresses.** Schemes, fields,
   relations, journals, fragments, patterns and chains are defined there as
   now, and so are the addresses documents render at: a scheme's `output`,
   `render` and `cite`, a journal's `output`. Defining a chain or a pattern
   says what it is; rendering it is a publication's.

2. **A publication is a file.** luria.yaml lists them:

   ```yaml
   publications:
   - record/publications.d/*.yaml
   ```

   and each file holds:

   ```yaml
   name: repo                 # defaults to the file's stem
   renders: [indexes, books, chains, patterns, reports, record, readme]
   views:                     # ADR-130's grammar, unchanged
     bootloader:
       template: record/views.d/CLAUDE.md.j2
       output: CLAUDE.md
   out: null                  # null: write into the tree, committed
   ```

   - `renders` names which built-in renderers run, each at the addresses
     luria.yaml gives: `indexes` (scheme indexes and documents), `books`
     (journals), `chains`, `patterns` (pattern pages with an `output`),
     `reports`, `record` (the record description) and `readme` (the
     marked README regions). Omitted means none.
   - `views` is today's top-level key, moved: `template`, `output`, `each`,
     `pin`. Template paths still resolve from the project root, so moving a
     view moves no template.
   - `out` set to a directory makes a **build publication**: every output
     is written under that directory and nothing in the tree changes. A
     build publication is never committed, never checked by `--check`, and
     invisible to the lint, which is what lets several combinations of the
     same views exist side by side. `out: null` is a **committed
     publication**: it writes into the tree, as `luria index` does today.
   - Pins are per publication, in `<file stem>.lock.json` beside the file,
     so two publications can pin views of the same name.

3. **Commands take a publication.** `luria index`, `--check` and
   `--verify` accept `--publication NAME` (or `a,b`), and the generate
   action a `publication` input. With none, `luria index` renders every
   committed publication, which is today's behaviour for a record that has
   one. A build publication runs only when named, and alone; `--check`
   refuses it. `--check` on one publication does not call another's outputs
   orphans: the orphan sweep covers only the directories the selected
   publications write into. A build publication sweeps nothing, and its
   README regions are written to a copy under its directory.

4. **The lint reads the union of committed publications.** Generated paths,
   owned view directories and the collision check (`claims`) span every
   committed publication. Two committed publications may not write the same
   path, as two renderers may not today; build publications are checked
   only against themselves.

5. **Concretizing renders nothing.** `luria concretize` numbers, renames
   and rewrites the sources and stops. A record that wants the views
   re-derived after concretizing runs `luria index` after it; that is a CI
   decision, not something concretize decides ([DP-019](../principles.d/DP-019.md):
   configuration says what the record is, CI says when the work
   runs). The generate action's `views` input keeps meaning what it says.

6. **`luria link --fix` reads committed publications only** when it renders
   views in memory to repair anchors, since only committed outputs are
   link targets in the tree.

7. **No `publications:` means one implicit publication.** A config without
   the key behaves exactly as today: one committed publication with every
   renderer and luria.yaml's own `views:`. A config with the key may not
   also keep top-level `views:`; the loader refuses the mix and names the
   upgrade. `luria upgrade publications` writes
   `record/publications.d/default.yaml` from the current `views:`, pattern
   outputs and renderers, adds the `publications:` key and removes
   `views:`, so the first run after it renders the same files.

## Alternatives considered

- **A second config file passed with `--config`.** It would let a run swap
  the whole configuration, but every publication would have to repeat the
  record's definition, and the lint would have no way to know which outputs
  are views. The record would stop being one thing.
- **Publications inline in luria.yaml, as `publications.NAME.views`.** It
  keeps one file ([ADR-098](ADR-098.md)), but the owner asked for files that can be run
  independently, and a build publication used by one consumer (a site, a
  report for a reader) belongs beside that consumer's work, not in the
  record's definition. [ADR-098](ADR-098.md)'s rule was one format and vocabularies
  declared once; publications keep both: YAML, and no vocabulary is
  declared in them.
- **Moving the scheme addresses into publications too.** Then a scheme's
  index could live at different paths in different publications, and the
  links `luria repair` writes into the sources would depend on which
  publication was loaded. The addresses are part of what the record is.
- **Keep `views:` and add a `--only NAME` filter to `luria index`.** It
  answers "run one view" but not "different combinations": there is still
  one set, and no way to render a combination outside the tree.
- **Status quo.** A record publishing elsewhere keeps eleven view
  definitions it does not render, and every concretize run rewrites them.

## Consequences

- A record can keep a small committed publication (CLAUDE.md, README
  regions, the record description: what [ADR-149](ADR-149.md) says stays in the
  repository) and any number of build publications for readers, without
  any of them changing what the record is.
- mantle, or any other consumer, can be pointed at a publication by name.
  Turning a publication's views into the queries [ADR-149](ADR-149.md) sends to mantle is
  a later decision; this one only gives that input a home.
- Nested records ([ADR-077](ADR-077.md), [ADR-078](ADR-078.md)) render their own implicit or default
  publication when the parent renders; choosing a child's publication by
  name is left until a record needs it.
- Dropping a renderer or a view from the committed publications makes its
  files in the tree sources to the lint, which reports what it finds in
  them; the change that drops it deletes them.
- Links from a build publication's pages into the sources are relative to
  the tree, so they resolve only where the build directory stands in for
  it, or once a consumer stages it.
- The configuration reference gains the new key. `luria init` still
  scaffolds `views:` in luria.yaml; a scaffold with a publication file is
  left until a new record wants one.
- First application: nucleation, whose CI stopped rendering on 2026-12-23,
  moves its views into a committed `repo` publication (the bootloader and
  what agents read) and a build publication for the rest, and its
  concretize step stops rewriting views.
