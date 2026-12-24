---
status: Proposed
title: "luria renders no views: views and their publication are mantle's"
version: 1
tags:
- architecture
- views
date: '2026-12-24'
summary: >-
  luria keeps what a record is: its schemes, fields, relations, patterns and
  chains, the lint over them, `luria export`, and the commands that write
  sources (`new`, `repair`, `concretize`, `collect`). Everything rendered
  from the record is mantle's, as mantle's [MA-ADR-010](https://github.com/dmarx/mantle/blob/main/record/decisions.d/ADR-010.md) already holds:
  - a view is a parameterized query and a layout;
  - a publication binds views to web routes and to markdown files.
  `luria index`, luria's Jinja views, its built-in generators and `luria
  site` are deprecated in 3.0. They are removed once mantle writes each kind
  of page a record commits and matches luria's output. Rejected:
  - publication files in luria ([#474](https://github.com/dmarx/luria/issues/474), closed);
  - finishing [ADR-147](ADR-147.md)'s luria-side view engine;
  - keeping both renderers indefinitely.
influenced_by:
- ADR-130
- ADR-147
- ADR-149
---

# ADR-tmpaq8zu: luria renders no views: views and their publication are mantle's

## Context

Three configurations say what is rendered from a record, and each assumes
it is the only one:

- **luria.yaml's `views:`** and luria's built-in generators: scheme indexes,
  books, chains, reports, the record description and README regions. These
  render markdown at `luria index` ([ADR-130](ADR-130.md)). [ADR-147](ADR-147.md) proposed porting the
  generators to templates over one luria view engine, and [ADR-149](ADR-149.md) proposed
  running those templates in the browser.
- **mantle's `views.yaml`**: list views per scheme, term indexes, the
  document page, field display, search fields and manuscripts. It is
  rendered by mantle in the visitor's browser.
- **dmarx/luria#474**: publication files in luria, choosing among luria's
  renderers and views.

The owner, on 2026-12-24, after [#474](https://github.com/dmarx/luria/issues/474): "I want mantle to be the web
publisher for 3.0. maybe mantle should be responsible for any optional
markdown textfile publishing as well and that's where the inconsistency
here is? a confusion in scope resulting in overlapping responsibilities?"

It is that confusion. mantle's [MA-ADR-010](https://github.com/dmarx/mantle/blob/main/record/decisions.d/ADR-010.md), which is Active, already assigns the
views to mantle: "a view is a query and a layout: mantle runs the query on
demand in the browser, and the same query and layout write the committed
pages". luria's own record never caught up. [ADR-147](ADR-147.md) and [ADR-149](ADR-149.md) predate
that split, and [#474](https://github.com/dmarx/luria/issues/474) put publication beside them.

The owner also wants a page on the web to be parameterized. A luria view
has an `output` path, so by construction it is a text file, and a text
file has to fix its parameters. The construct that can serve both
surfaces is a query with declared parameters. dmarx/simple-substrate's
experiment had that shape: a view is a query, finite parameter domains and a
template; a separate publication file binds views to markdown documents and
to the HTML pages its site builds, and both publishers read the same view.

## Decision

1. **luria owns what the record is, and nothing rendered from it.** That
   covers:
   - schemes, fields, vocabularies and relations;
   - patterns and chains: their meaning, their parse tree and the lint over
     them;
   - `luria export`, the interface mantle reads;
   - the commands that write sources: `new`, `repair`, `concretize`,
     `migrate` and `collect`.

   A pattern or a chain is still declared in luria.yaml, because what it
   means is a fact about the record. Rendering it is a view's job.
2. **mantle owns every view and every publication**, with or without a
   browser ([MA-ADR-010](https://github.com/dmarx/mantle/blob/main/record/decisions.d/ADR-010.md)):
   - a view is a query with declared parameters, plus a layout;
   - a publication binds a view either to a web route, where it may leave
     parameters open for the visitor, or to a markdown file, which fixes or
     enumerates them;
   - the markdown is committed or written to a build directory, as the
     publication says.

   The design is mantle's to record. This decision only gives it the
   scope.
3. **Rendering in luria is deprecated in 3.0 and removed at parity.**
   - `luria index`, `views:`, the built-in generators, `luria site`,
     `luria views` and the README regions keep working through 3.x, and
     each warns once per run that it is deprecated.
   - Each is removed when mantle writes the same kind of page for a real
     record and its output matches luria's, or every difference is named.
     This is [MA-ADR-010](https://github.com/dmarx/mantle/blob/main/record/decisions.d/ADR-010.md)'s point 4, applied to luria's examples and its
     own record as well.
4. **Composed prose is a view too.** CLAUDE.md, the README and a
   manuscript are compositions of addressed entries ([ADR-tmplopy6](ADR-tmplopy6.md)). The
   prose moves out of templates and into the record, so no free-prose file
   needs a renderer of luria's own.
5. **A source's references are luria's to standardize; their targets on a
   surface are the publisher's** ([ADR-tmpxgw5d](ADR-tmpxgw5d.md)). A source may write a
   reference as a markdown link, relative to the source file itself, or as
   a wikilink. `luria link --to` converts between the two, and mantle
   resolves either for each surface it writes. With no rendering frame left
   in luria, the source file is the only frame it can link from.

## Alternatives considered

- **Publication files in luria ([#474](https://github.com/dmarx/luria/issues/474)).** It works: the branch is built and
  its tests pass. But it is a third configuration of the same thing.
  Its `renders:` list names luria's code paths rather than views, and it
  cannot express a web page.
- **Finish [ADR-147](ADR-147.md) in luria: every generator as a template over one view
  engine.** That gives one view engine per repository, two in all, and
  [MA-ADR-010](https://github.com/dmarx/mantle/blob/main/record/decisions.d/ADR-010.md) rejected keeping Jinja views in luria for that reason.
- **Keep both renderers indefinitely.** Then each kind of page has two
  implementations, and they drift. The deprecation has an end condition so
  that this does not happen.

## Consequences

- luria 3.0's command surface shrinks to the record and its checks. The
  view checks in `luria index --verify` (`retired-transclusions`,
  `view-drift`) move with the views to mantle.
- Supersedes [ADR-130](ADR-130.md) once its removal lands. Until then [ADR-130](ADR-130.md) describes
  what is deprecated. [ADR-147](ADR-147.md) and [ADR-149](ADR-149.md) are superseded by this decision
  together with mantle's publication decision.
- `luria lint` loses the generated-path exemptions as the views leave. A
  committed markdown file mantle writes carries its own stamp, and luria
  is told about it the same way it learns any path it does not scan.
- Development moves to mantle until parity (the owner, 2026-12-24: "I'm
  perfectly happy to shift our development focus over to mantle").
- dmarx/luria#474 is closed. Its only change that holds regardless,
  concretize rendering nothing, ships alone as dmarx/luria#475.
