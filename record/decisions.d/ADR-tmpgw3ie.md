---
status: Proposed
title: 'A run started by hand can do what a push or the schedule does'
version: 1
tags:
- process
date: '2026-12-07'
summary: >-
  luria's CI, and the docs workflow `luria init` scaffolds, take two inputs
  when started by hand. `docs`, on by default, runs docs-generate and
  docs-lint as a push to the default branch does, on that branch only.
  `collect`, off by default, runs the weekly collection, after
  docs-generate and from the branch tip. Rejected: a separate workflow per
  job, which duplicates the jobs it would replace; and running every job on
  any manual run, which commits a collection nobody asked for.
---

# ADR-tmpgw3ie: A run started by hand can do what a push or the schedule does

## Context

On 2026-12-07 a GitHub Actions outage stranded the push run for the merge
of [#430](https://github.com/dmarx/luria/issues/430). GitHub would neither start it nor cancel it ("Cannot cancel a
workflow re-run that has not yet queued").

A run started by hand could test and collect, but not do what the push run
was for. docs-generate and docs-lint ran on `push` alone, so the merge's
temporary decision code stayed temporary on main, and its views stale,
until the next push. Nucleation's workflows, copied from the template, have
the same gap.

## Decision

1. **`workflow_dispatch` takes `docs` and `collect`**, both booleans.
2. **`docs`, default on**, runs docs-generate and docs-lint when the run is
   on the default branch. Elsewhere the two jobs skip, because codes are
   concretized only where merges serialize ([ADR-049](ADR-049.md)).
3. **`collect`, default off**, runs the collection. A manual run then
   commits no more than a push would, unless collection is asked for.
4. **Collection follows docs-generate** (`needs:`, with `!cancelled()` so it
   still runs when docs-generate is skipped) and checks out the branch tip.
   Both jobs push as the bot, and the second push would otherwise be
   rejected as out of date.
5. **The template carries the same shape**, as [ADR-029](ADR-029.md) has it: luria's CI is
   the worked example of the workflow adopters get.

## Alternatives considered

- **A workflow per job** (`regenerate.yml`, `collect.yml`). It copies the
  jobs' steps, and the copies drift from the jobs they stand in for.
- **Every job on any manual run**, as `collect` ran before this. A run
  started to replace a lost push would also commit a collection off its
  cadence ([ADR-002](ADR-002.md)).
- **Wait for the next push.** That is the status quo. It leaves main's
  codes temporary for as long as nobody merges.

## Consequences

- Starting CI by hand no longer collects unless `collect` is set. The
  scheduled run is unchanged.
- An adopter's workflow changes only when they copy the template again;
  `luria init` writes the new shape.
- Verified by `tests/test_workflow_dispatch.py`, which reads both workflows.
  GitHub parses the workflow on this pull request's own run. actionlint was
  not run.
