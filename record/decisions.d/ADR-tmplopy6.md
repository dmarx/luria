---
status: Proposed
title: 'Prose a composed output carries is held in addressed record entries, and the output is a view that selects and orders them'
version: 1
tags:
- views
- record
date: '2026-12-24'
summary: >-
  CLAUDE.md, a README, a brief and a manuscript are compositions. Their prose
  moves out of Jinja templates into entries the record addresses: each
  passage is a document with a code, standing, history and citations. A
  composite entry orders its parts through a declared relation (`parts:`),
  and parts may be composites, so a composition is a tree. The output file
  is a mantle view that selects a composition and lays it out. Only
  derived parts, such as a list of principles, remain queries in the view.
  A passage can then be cited, linted, superseded and reused across
  outputs. Rejected:
  - a template layout in mantle, which keeps the prose outside the record;
  - leaving these files hand-written.
influenced_by:
- ADR-037
- ADR-130
---

# ADR-tmplopy6: Prose a composed output carries is held in addressed record entries, and the output is a view that selects and orders them

## Context

This repository's CLAUDE.md is a view over a Jinja template
(`record/views.d/CLAUDE.md.j2`, [ADR-130](ADR-130.md)). Its working agreements are prose
inside that template, with the list of principles in force and the
generated paths derived around them. In nucleation, briefs are composed the
same way ([NU-ADR-189](https://github.com/dmarx/nucleation/blob/main/record/decisions.d/ADR-189.md)), and manuscripts are being written as hierarchies of
passages drawn from the record.

Prose that sits in a template is not in the record:
- it has no code, so it cannot be cited, and its citations are not linted;
- it has no standing, so it cannot be superseded;
- it cannot be reused in another output without being copied.

Once views are mantle's ([ADR-tmpaq8zu](ADR-tmpaq8zu.md)), a template full of prose is also
the one thing mantle's fixed layouts cannot render. The owner, 2026-12-24:
"I want composing text to be a first-class feature of our tooling here. The
same way we are moving towards composing manuscripts from hierarchically
composed chunks of text, we should be able to compose outputs like
CLAUDE.md as well. The main thing that needs to change is moving the prose
from the jinja template into addressed luria items that can then be
selected and composed into the view."

## Decision

1. **A passage is an entry.** A record that composes outputs declares a
   scheme for its passages, named by the record (this one: `SEC`). Each
   passage carries:
   - a code;
   - a title, which is the passage's heading when it is laid out;
   - its body;
   - the ordinary frontmatter: status, version, history and the references
     its scheme declares.
2. **Composition is a declared relation.** A composite entry lists its
   parts in order under a reference field the record declares (`parts:`,
   many, ordered). A part may itself be a composite, so a composition is a
   tree. What the field means is luria's to check:
   - a part resolves;
   - a part is not a retired document unless the composite acknowledges it;
   - the tree has no cycle.
3. **An output is a view over a composition.** mantle's view selects the
   root and walks `parts:`. It lays each passage out at its depth and
   inserts each derived part, such as the principles in force or the
   generated paths, as a query the view names at that place in the tree. A
   derived part is a part that names a query instead of holding a body.
4. **Where a passage came from is visible.** A composed output may show,
   for each passage, its code and the entries it is grounded in, as
   simple-substrate's README shows `SEC-001 · grounded in ADR-001`. Whether
   it does is the view's choice.

## Alternatives considered

- **A template layout in mantle.** It renders today's CLAUDE.md.j2 as it
  is, but the prose stays outside the record, and every reason above
  still holds.
- **Hand-written files.** These are what [ADR-037](ADR-037.md) already replaced for the
  parts that drift. The rest drifts too, more slowly.
- **One entry per output, with the whole file as its body.** It is
  addressable, but nothing inside it can be cited or reused, and that is
  what composition is for.

## Consequences

- Moving this record's CLAUDE.md is the first application: its template's
  prose becomes `SEC` entries and a composite, and the bootloader view
  becomes a composition view in mantle. The same move applies to
  nucleation's briefs ([NU-ADR-189](https://github.com/dmarx/nucleation/blob/main/record/decisions.d/ADR-189.md)) and to its manuscripts.
- A passage cited by two outputs is one entry, so editing it changes both.
  That is the point, and it is also the risk, and the lint's reliance
  checks cover it like any other citation.
- `parts:` is an ordered list. Its order is part of what the composite
  asserts, so reordering a passage is a revision of the composite, with a
  history entry.
