---
status: 'Proposed'
title: "luria reads where mantle's publication writes, and leaves those files alone"
version: 1
tags:
- views
- architecture
date: '2026-12-24'
summary: >-
  luria reads the output paths of views.yaml's files: bindings, and only those. luria index then neither writes, reports stale, nor sweeps them, and a value page mantle writes is linked wherever luria links a value's page. Rejected: naming the same paths again in luria.yaml, a second copy of views.yaml that would drift ([DP-003](../principles.d/DP-003.md)).
influenced_by:
- ADR-171
---

# ADR-tmpni9pq: luria reads where mantle's publication writes, and leaves those files alone

## Context

[ADR-171](ADR-171.md) moves every page rendered from a record to mantle, one kind at a time as
mantle reaches parity. By 2026-12-24 mantle wrote CLAUDE.md, a scheme's
index and its value pages byte for byte as luria did (mantle#67, [#68](https://github.com/dmarx/luria/issues/68)). The
owner then asked: "move the luria views over to mantle".

Dropping luria's `views:` for the value pages is not enough, because luria
still treats both kinds of page as its own:

- every index-rendered scheme's index is written by `luria index`, and
  `--check` reports a different copy as stale;
- every grouped field's directory is a *view directory*. `luria index`
  deletes any `.md` file there that it didn't write, so it would delete each
  page mantle writes;
- a value is linked to its page only when a luria view renders one, so the
  site's links to value pages would go.

luria has to know which files are mantle's. CLAUDE.md never raised this,
because no luria view directory holds it.

## Decision

1. **luria reads the publication's `files:`, and only where each file
   lands.** `views.yaml` beside luria.yaml is read for each binding's
   `output`, and a value-page binding's `each: SCHEME.field`. What a binding
   lays out, and whether it is valid, stays mantle's. luria interprets
   nothing else in the file. With no `views.yaml`, nothing changes.
2. **luria writes none of those files, reports none stale, and sweeps
   none.** An index mantle writes isn't rendered, and a directory of mantle's
   value pages isn't luria's to sweep. mantle sweeps it instead: a value-page
   binding owns its directory (mantle#70).
3. **A value page mantle writes is linked as a luria view's was.**
   `value_page` answers from the publication when no view renders the field,
   so `luria site` and anything else that links a value keep their links.
4. **These files are still generated.** They stay outside the lint's scan
   and the docs index, as before. Only the writer changed.

## Alternatives considered

- **Name the paths again in luria.yaml** (a `published:` list). It is
  explicit, and luria would never open mantle's file. But it would be a
  hand-maintained copy of views.yaml. A binding added there and not here
  would be written by both, and the stale check would fight mantle. A
  binding removed there and not here would leave a page nobody writes
  ([DP-003](../principles.d/DP-003.md)).
- **A per-scheme switch to stop rendering the index** (`index: false`).
  It covers one kind of page, and the next kind would need its own switch.
  It also leaves the swept directories and the value links unsolved.
- **Let both write, with mantle second.** luria's index lacks the value links
  once its views are gone, so the two copies would differ. `--check` would
  then fail on every branch, against a file it can't be made to write.

## Consequences

- The ADR index and its 16 value pages are mantle's in luria's own record.
  luria's CI runs `mantle publish` after `luria index`, as it already did for
  CLAUDE.md.
- Each later kind moves the same way: add a `files:` binding, then remove
  luria's renderer for it, with no luria change in between.
- luria now depends on the name of mantle's file, `views.yaml`, and on
  the `output` and `each` keys. mantle's publication decision owns those
  names.
