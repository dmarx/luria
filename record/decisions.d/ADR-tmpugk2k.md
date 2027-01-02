---
status: Active
title: "luria and the records it scaffolds run mantle's main, unpinned"
version: 1
tags:
- process
- site
date: '2027-01-02'
summary: >-
  luria's CI and Pages, and the workflows `luria init` writes, use
  `dmarx/mantle@main`, so a change to mantle reaches them on their next run
  and not by a pull request that moves a commit. It mirrors mantle's own
  choice to run luria's latest release. Rejected: unpinning luria alone and
  leaving new records pinned, and waiting for mantle to have releases.
influenced_by:
- ADR-178
---

# ADR-tmpugk2k: luria and the records it scaffolds run mantle's main, unpinned

## Context

Both of luria's uses of mantle, the publish action and the site action, were
pinned to a commit ([ADR-178](ADR-178.md)), so that a change to mantle reached this record
by a pull request here. The same commit was written into the template.

The commit dates from 2026-12-27, and mantle's `main` has had 110 commits since.
Nothing in a pinned record says so. mantle's guide to changing a page was tried on a
record `luria init` had just made, and its instructions would have done nothing
on the published site: that commit has no templates, and ignores the setting
without a word.

mantle settled the same question the other way: it installs luria's latest
release, unpinned, because the two are developed together
([mantle's ADR-034](https://github.com/dmarx/mantle/blob/main/record/decisions.d/ADR-034.md)).
The template already runs luria's own actions at `main`.

## Decision

`dmarx/mantle@main` and `dmarx/mantle/publish@main`, in this repository's
workflows and in the template's. mantle has no releases, so `main` is what
there is to follow.

A change in mantle that refuses a record turns that record's run red, and a
site that fails to build leaves the last one up. A change that builds and
looks different is published without a pull request in the record. Both are
accepted. A record that wants neither names a commit, and the template's
comments say so.

## Alternatives considered

- **Unpin luria's own workflows only.** A new record would still start on an
  old mantle that nobody moves, which is where the pin did harm.
- **Move the pin to today's commit.** It is stale again the next day, and every
  move is a pull request here for a change reviewed there.
- **Wait for mantle to tag releases.** Better for records that want to choose
  when to move, and worth doing. It doesn't exist yet.

## Consequences

- Records already scaffolded keep their pin until someone edits it. Changing
  the template doesn't reach them.
- The commit a run used is no longer in the workflow file. The site's
  `data/manifest.json` says which mantle built it (`build.mantle`), and the
  run's log says which the action was fetched at.
- Checked on this record with mantle's `main` at `00b2618`. Of the 63 files
  it writes, 62 match those committed here. The other, `docs/configuration.md`,
  differs in one line, the version of the luria that ran the check.
