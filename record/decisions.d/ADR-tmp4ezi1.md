---
status: 'Proposed'
title: 'A release is a collection point, and its notes are its changelog section'
version: 1
tags:
- record
- mechanism
- ci
date: '2026-12-20'
summary: >-
  A published release collects the changelog under its version: `luria
  collect --version TAG --at TAG` writes a `## TAG — <date>` section from the
  fragments the tag's tree holds, even over a batch of stubs. In the
  `changelog` style every fragment's `### Breaking` section is lifted into one
  `### Breaking` that opens the batch. `luria release-notes TAG` reads that
  section back out, with links absolute against the tag's tree, and the
  workflow puts it first on the release page, above the forge's generated
  list. A release is a cadence point, not a merge, so [ADR-002](ADR-002.md)'s race does
  not apply. Rejected: hand-written release notes, an `UPGRADING.md`, notes
  assembled from the fragments a second time, and merging every category
  across fragments.
influenced_by:
- ADR-002
- ADR-028
---

# ADR-tmp4ezi1: A release is a collection point, and its notes are its changelog section

## Context

dmarx/luria#464, filed after moving dmarx/nucleation from 2.0.0 to 2.2.0.
The upgrade instructions existed and worked as written, but nothing in the
release pointed to them:

- The GitHub release notes for 2.1.0 and 2.2.0 were the generated
  pull-request lists. They marked no change as breaking and linked no
  how-to, though 2.1.0 made the config refuse two keys ([ADR-164](ADR-164.md)) and 2.2.0
  removed two warning classes ([ADR-167](ADR-167.md)).
- `CHANGELOG.md` had no section for either. Both were cut between weekly
  collections ([ADR-002](ADR-002.md)), so their fragments, including the one naming the
  how-to, sat in `record/changelog.d/`.
- Nothing listed upgrades by version.

The assistant doing the bump read the release notes, the changelog, the
sdists and the fragments, and found the how-to only when the owner
suggested looking for one.

The weekly cadence was right about merges and wrong about releases. A
version is the unit a record moves across, and the changelog, collected by
date, had no unit to match.

## Decision

**A release is a collection point.** When a release is published, the
workflow runs:

```
luria collect --version TAG --at TAG --date <published> --commit
```

- **`--version`** heads the batch `## TAG — <date>`. It writes the heading
  even when only stubs were filed ("No user-facing changes."), so every
  version has a section and a missing one is a signal ([DP-015](../principles.d/DP-015.md)). A version
  the changelog already has a section for is not collected again, so a
  re-run job adds nothing.
- **`--at`** collects only the fragments the tag's tree holds. A fragment
  merged between the tag and the job stays for the next batch rather than
  being credited to a release it is not in.
- **`--date`** dates the section by the release's publication, not by the
  run.

**Breaking changes lead.** In the `changelog` style, each fragment's
`### Breaking` section is lifted into one `### Breaking` that opens the
batch, newest first. A fragment's other sections stay in its body, as
[ADR-028](ADR-028.md) kept them. The fragment template gains the heading, with what
belongs under it: what stops working, and the `luria upgrade` command or
how-to that moves a record across it, linked.

**The release notes are that section.** `luria release-notes TAG` reads the
version's section back out of the changelog rather than assembling it from
the fragments a second time ([DP-004](../principles.d/DP-004.md)). It makes relative links absolute
against `--link-base`, the tag's tree on the forge, resolving each from the
changelog's own directory, so a link to a how-to opens the how-to as it
stood at that release. `--body FILE` splices the notes into the release
body first, between markers. The forge's own list stays below them, and a
re-run replaces the notes instead of stacking a second copy.

**Why the race does not apply.** [ADR-002](ADR-002.md) refused per-merge collection
because a bot commit on every merge conflicts with in-flight rebases in the
very file fragments keep conflict-free. A release is published by a person,
rarely, at a moment they choose. It is a cadence point like the weekly run,
and a branch rebased across it meets one bot commit, as it does weekly.

The job ships in `luria init`'s template workflow as well as in this
repository's CI, so every record that collects a changelog gets it.

## Alternatives considered

- **Hand-written release notes.** Each release would need someone to write
  what the fragments already say. That is a second copy, written under
  release pressure, of what was filed with context loaded ([DP-003](../principles.d/DP-003.md), [DP-008](../principles.d/DP-008.md)).
- **An `UPGRADING.md` or `docs/upgrading.md`.** The issue's third option.
  A page listing per version what to run is the changelog's Breaking
  sections in another file, so it is either hand-kept and drifts, or
  generated from the same sections and adds a page to keep linked. The docs
  index points at the changelog's version sections instead, and
  `luria upgrade` already lists its commands with their removal conditions.
- **Notes assembled from the fragments directly**, before or instead of
  collecting. That would be two readers of one source, and the notes and
  the changelog would disagree the first time either changed shape. It
  would also leave the changelog without a version section, which is half
  the issue.
- **Merging every category across fragments**, as scriv does. [ADR-028](ADR-028.md)
  rejected it: within a batch, `### Added` and `### Fixed` read well per
  contribution. Breaking is the one category whose reader reads nothing
  else first, and lifting it alone costs one rule.
- **Collecting at the tag's commit instead of on the default branch.** The
  tag is already published, so a collection commit cannot be on it. The
  section lands on the default branch just after the tag, and the tag's
  own tree still holds the fragments. A release workflow that collects
  before tagging would fix that, but release creation by `GITHUB_TOKEN`
  does not trigger the publish workflow, so it would change how releases
  are cut. That is left for when the gap costs something.
- **Status quo.** It is what produced the issue.

## Consequences

- `CHANGELOG.md` has a section per version. The 2.1.0 and 2.2.0 sections
  were backfilled with `--at` from their tags, with Breaking sections added
  to the fragments behind them. Their release pages are edited to lead
  with the same notes, by `luria release-notes --body`, once this is on
  the default branch.
- A changelog fragment for a breaking change carries a `### Breaking`
  section. Nothing enforces that. A change a reader would have to discover
  from a load error is still one the author has to recognize.
- The tag's tree has the fragments but not the section. The sdist of a
  release therefore does not carry its own notes, and the release page and
  the default branch's changelog do.
