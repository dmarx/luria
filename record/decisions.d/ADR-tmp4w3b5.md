---
status: 'Proposed'
title: '`body` is reserved for a document''s prose: no field may take the name'
version: 1
tags:
- record
- mechanism
date: '2026-12-22'
summary: >-
  `body` names a document's prose, the text beneath its frontmatter: what
  `luria new --body` writes ([ADR-117](ADR-117.md)) and the export's `documents.body`
  holds. Until now a scheme could also declare a `body` field and a
  document could write `body:`, and the export then carried two bodies, one
  in `documents` and one in `fields`, while `luria new --body` could only
  ever fill the first. A scheme declaring `body` under `fields` or
  `references` is refused, and a document writing `body:` in its
  frontmatter is a lint violation. Consumers such as mantle may then treat
  `body` as the prose without asking which body is meant.
---

# ADR-tmp4w3b5: `body` is reserved for a document's prose: no field may take the name

## Context

[ADR-117](ADR-117.md) gave `body` a meaning: `luria new --body TEXT`, and a draft's
`body` key, hand over a document's prose, written beneath the frontmatter.
The export holds it as `documents.body`. Nothing stopped a record using the
same name for a field. A scheme could declare `body` (with any constraint,
so it isn't refused for declaring nothing), a document could write
`body:` in its frontmatter, and `luria lint` passed both.

A record that does gets two bodies. Tried on a throwaway record: the export
carried the prose in `documents.body` and the field in a `fields` row named
`body`, with different text. `luria new --body` filled the prose, so the
declared field could not be set from the command line, and a
`required_when` on it failed the very document `luria new` had just made.

The owner asked for the name to be held: "it's reasonable to hold on to
`body` to mean the free text beneath the frontmatter." mantle had just
made the fields its search reads configurable, and refuses `body` there
because the prose is always read. That refusal is only sound if no record
can have a field by the name.

## Decision

`body` is reserved for a document's prose.

- **Config.** A scheme declaring `body` under `fields` or under
  `references` is refused when `luria.yaml` loads, naming the key and
  saying why. This is the refusal `references` already gives a field
  named `CITES`, for the same reason: one name must not mean two things.
- **Documents.** A document writing `body:` in its frontmatter is a lint
  violation: move the text beneath the frontmatter, or rename the field.

The name is held in one place (`config.BODY`), and both checks read it.

## Consequences

- A consumer of the export can treat `body` as the prose: there is no
  `fields` row by that name to confuse with it.
- A record already using `body` as a field fails to load, or fails lint,
  on upgrade. None of the owner's records does: mantle,
  anthology-of-the-sota and nucleation all lint without the new finding.
- `title` is not reserved this way: it is a frontmatter field every
  document writes, and the export's `documents.title` is that field.
  `body` is the one name whose value lives outside the frontmatter.

## First application

mantle's `search.fields` refuses `body` (dmarx/mantle#43), relying on this
reservation.
