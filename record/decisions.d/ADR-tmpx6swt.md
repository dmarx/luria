---
status: Proposed
title: 'A code split across a line at its hyphen is rejoined by the repair'
version: 1
tags:
- record
date: '2026-12-07'
summary: >-
  A code a line wrap split at its hyphen (`CLAIM-` ending one line, `1081`
  opening the next) is reported by the lint as `split-codes` and rejoined by
  `luria repair`, before the link fixer, so it is linked in the same pass. A
  code is rejoined only when the joined spelling names a document or a former
  spelling of one. On one line, `CLAIM- 1081` is rejoined in frontmatter,
  where a YAML dumper folds a wrapped scalar's break into a space, and left in
  the body, where it is how a record quotes the defect. Rejected: rejoining
  the one-line form everywhere, which rewrites quotations; and fixing only the
  wrappers, which leaves what they already wrote.
---

# ADR-tmpx6swt: A code split across a line at its hyphen is rejoined by the repair

## Context

Python's `textwrap` breaks at hyphens unless told not to
(`break_on_hyphens=False`). A script that rewraps a record's prose therefore
turns `CLAIM-1081` into `CLAIM-` at the end of one line and `1081` at the start
of the next. No scan reads that as a code. It is never linked, never checked
against the document it names, and never renumbered by concretization when
its tail is temporary. A reader of the rendered page sees a broken code.

On 2026-12-07 nucleation found 81 such sites, written by at least two of its
own sweep scripts, and fixed them by hand
([dmarx/nucleation#1031](https://github.com/dmarx/nucleation/pull/1031)):

- 77 had the break.
- 4 had `CODE- tail` on one line. Two of those were real citations in
  frontmatter summaries: a YAML dumper had written back a wrapped folded
  scalar, and folding turns its line break into a space. The other two were
  in body prose, quoting the defect ("split codes like `CLAIM- 1081`"), and
  had to be restored after the fixing script rewrote them.

Nothing in luria reported any of them.

## Decision

1. **`luria lint` reports a split code** in the warning class `split-codes`,
   one row per site: `path:line CLAIM-⏎1081 → CLAIM-1081`. The class can be
   raised to a failure under `lint.fail_on` like any other.
2. **`luria repair` rejoins it, first.** The link fixer runs next, so a
   rejoined code is linked in the same pass, and a rejoined temporary
   spelling that has since been concretized is upgraded by the legacy-spelling
   repair later in the same run.
3. **A code is rejoined only when the joined spelling names something**: a
   document of the scheme, or a former spelling of one (`formerly:` and the
   other aliases `alias_number` reads). A hyphenated word that happens to end
   a line before a number is left alone.
4. **The break may carry indentation**, which a folded YAML scalar or a list
   item's hang puts on the continuation line.
5. **On one line, `CODE- tail` is rejoined in frontmatter only.** In the body
   it is how a record quotes the defect, and is left.
6. **Fenced blocks, code spans and `formerly:` lists are skipped**, as the
   legacy-spelling repair skips them.
7. The files scanned are the legacy-spelling repair's: the documents the
   reference rules apply to, plus the configured code globs.

## Alternatives considered

- **Rejoin the one-line form everywhere.** It would have rewritten nucleation's
  two quotations of the defect, and turned a sentence about a split code into
  one about a whole one.
- **Leave the one-line form everywhere.** It would have missed nucleation's two
  real citations, both in frontmatter, where nothing quotes a defect.
- **Fix the wrappers only.** That is what each script's author does once the
  defect is found, and it leaves every code the script already wrote. Nor can
  luria reach a project's own scripts.
- **Rejoin any `PREFIX-` at a line's end.** Without the check that the joined
  code names something, a line ending in a hyphenated word before a number
  would be joined into a code nobody wrote.
- **Status quo.** A split code goes unreported and does not resolve.
  Nucleation's sites had gone unnoticed since they were written.

## Consequences

- Fired on nucleation's tree from before [#1031](https://github.com/dmarx/luria/issues/1031), the lint reported 79 sites:
  [#1031](https://github.com/dmarx/luria/issues/1031)'s 79, and neither of the two quotations. The repair, followed by the
  legacy-spelling upgrade, rejoined the same codes, to the same numbers, in
  the same 76 files that [#1031](https://github.com/dmarx/luria/issues/1031) changed by hand. On nucleation's current
  staging it reports none.
- Every repair and lint scans each file once more, for a substring check per
  scheme before any regex. On nucleation's tree the scan took about 13
  seconds.
- A one-line `CODE- tail` in body prose is still invisible when it is not a
  quotation. Nothing seen so far writes one.
- Verified by `tests/test_split_codes.py`.
