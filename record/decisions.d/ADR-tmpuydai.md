---
status: Proposed
title: 'A record binds bundles of checks to roles in its config, and luria hard-codes no file set'
version: 1
tags:
- record
- lint
date: '2026-12-27'
issue: '#520'
influenced_by:
- ADR-167
- ADR-180
summary: >-
  Which files get which text checks is the record's config, not luria's
  code. A top-level `checks:` table names bundles: each is a list of
  checks or other bundles. A role ([ADR-167](ADR-167.md)) names the bundles its
  files get, and a file gets the union of its roles' bundles. luria ships
  no built-in bundle and no built-in file set: `doc_files()` and
  `code.globs` become roles and bundles written into each record's
  config by `luria init` and by an upgrade that reproduces today's
  behaviour. A role that matches nothing, a bundle that names an unknown
  check and a role that names a generated file are refused, and `luria
  lint --explain PATH` says what a file gets. `luria lint` can run one
  bundle or one role, so CI can split by check. Rejected: a narrow
  `prose:` key for hand-written pages; bindings written on each check;
  checks listed on each role with no bundles; built-in bundles a record
  extends; and linting only the files a change touched.
---

# ADR-tmpuydai: A record binds bundles of checks to roles in its config, and luria hard-codes no file set

## Context

luria's text checks read a file's text whatever kind of file it is: the
codes it cites, the links it makes, the way it spells them. Each one reads a
file list fixed in Python, and the lists disagree:

- `doc_refs.doc_files()` names `README.md`, `CLAUDE.md`, `AGENTS.md`,
  `CONTRIBUTING.md`, every fragment target, and the files in every scheme,
  fragment and journal directory. The wikilink check, the bare-reference
  check, broken link targets, the anchor check, `link --fix` and
  `repair`'s linking read this list.
- `doc_files()` plus `code.globs` is what citation status, split codes,
  legacy spellings and `concretize`'s renumbering read
  (`doc_refs._reference_files()`, `ref_status._scanned_files()`).

So a file named in `code.globs` has its codes checked but not its links
([#520](https://github.com/dmarx/luria/issues/520)). Since [ADR-180](ADR-180.md) luria reads nothing under `docs/`, and the advice for a
hand-written page there is to name it in `code.globs`. `dmarx/nucleation`
took that advice for its `docs/README.md`, which had two dead links that
3.1 no longer reports. A check that does not run reads exactly like one
that passed ([DP-015](../principles.d/DP-015.md)).

The fix that suggests itself, giving `code.globs` files the link checks,
breaks a different file set. luria's own `code.globs` names
`template/**/*.md`, the init template's pages, whose relative links resolve
in the project `luria init` writes, not here. The two lists are doing two
jobs the config never names: code that cites the record, which needs its
references checked, and hand-written prose, which needs everything a source
document gets. An awkward structure reports a distinction the model has
stopped expressing ([DP-016](../principles.d/DP-016.md)). Here the distinction is between sets of
files and what each set needs, and the record cannot state it.

Roles ([ADR-167](ADR-167.md)) already name sets of files in config. A declared pattern
such as `retired-citations` already runs over a role:
`(w:scanned)-[:CITES]->…`. The built-in text checks are what remain bound
to lists in code.

## Decision

1. **Bundles.** A top-level `checks:` table names bundles. A bundle is a
   list whose entries are check names or other bundles' names. Every
   text check gets a name, including the ones reported today as violations
   rather than as a warning class (the wikilink, bare-reference and anchor
   checks); the names below are illustrative. A bundle that
   names an unknown check, names itself through other bundles, or is empty
   is refused when the config loads.

   ```yaml
   checks:
     references: [unresolved-codes, split-codes, legacy-spellings,
                  foreign-temp-codes, workflow-temp-codes]
     prose: [references, broken-targets, wikilinks, bare-references, anchors]
   ```

2. **Roles name bundles.** A role gains a `checks:` key, which is one
   bundle's name or a list of them. A role names bundles, never checks
   directly, so "what does this file get?" always reads role → bundles.
   A file gets the union of every bundle of every role that names it.
   Config has no subtraction: a file kept from one check is acknowledged
   in the file with that check's directive, which carries a reason.

   ```yaml
   roles:
     sources:
       sources: true
       paths: [README.md, CLAUDE.md, AGENTS.md, CONTRIBUTING.md]
       checks: prose
     pages:     {paths: ["docs/README.md"], checks: prose}
     code:      {paths: ["luria/*.py", "tests/*.py"], checks: references}
     templates: {paths: ["template/**/*.md"], checks: references}
   ```

3. **No built-ins.** luria ships no bundle and no file set. `doc_files()`
   and `code.globs` stop being luria's: what they named is written into
   each record's config, where it can be read and changed. A role may
   name the record's own sources as `sources: true`: every file in every
   scheme, journal and fragment directory, plus each fragment target, read
   from those declarations rather than copied as globs that drift from
   them ([DP-003](../principles.d/DP-003.md)). That is beside `paths:`, not instead of it, and beside
   the existing `scanned: true`.
4. **What a check reads, its fixer reads.** `link --fix` and `repair`'s
   linking run over the files whose bundles include the check they answer,
   so a fixer never edits a file its check does not read. `concretize`
   is the exception. It runs over every file any role names, whether or
   not the role has checks: a temporary code left unrenumbered in any file
   is a dangling citation, so renumbering is not optional for any file.
5. **Refused, not skipped.** When the config loads, these are refused,
   each with what to change:
   - a role with `checks:` that matches no file;
   - a bundle no role names;
   - a role whose globs match a file luria or mantle generates. [ADR-180](ADR-180.md)
     holds: luria reads no generated page, and a role is how it would
     start to.
6. **Visible.** `luria lint --explain PATH` prints the roles that name a
   file, their bundles, and the checks those resolve to. The generated
   configuration reference lists every bundle and role with what it
   resolves to, from the export, so no prose copy of the bindings exists.
7. **Selectable.** `luria lint --checks NAME` runs one bundle or one check,
   and `--role NAME` runs one role's bindings. Each runs over its whole
   file set. A CI job can run `references` while another runs `prose`, and
   the union of the jobs is the full lint.
8. **Severity is unchanged.** `lint.fail_on` stays keyed by check class.
   A check fails the run wherever it fires, whichever role brought it
   there.
9. **Out of scope.** Record checks, which read documents as nodes
   (`one-sided-relations`, `broken-chains`, `inert-status` and the like),
   keep their scheme and relation scoping. A declared pattern keeps the
   role its `match:` names, as `retired-citations` names `scanned`, and is
   not a bundle member. `--quick` keeps its meaning.
10. **Migration.** `luria upgrade check-bundles` writes today's behaviour
    into the config: a `references` bundle and a `prose` bundle with
    today's exact members, a `sources` role carrying `prose` and the four
    agent files, and a `code` role carrying `references` from
    `code.globs`. It then deletes `code.globs`, which the loader refuses
    from then on, naming the upgrade. A record's lint findings must be
    the same before and after the upgrade, file for file, and the upgrade's
    tests assert that on luria's own record and the examples. `luria
    init` writes the same tables into a new record.

## Alternatives considered

- **A narrow `prose:` key** listing hand-written pages that get every
  check. It fixes [#520](https://github.com/dmarx/luria/issues/520) and nothing else. The two hard-coded lists stay in
  code, and the next file that needs a third combination needs a third
  key.
- **Bindings on each check** (`lint.checks.broken-targets.over:
  [roles]`). It answers "what does this check read?" well, but not
  "what happens to my file?": a reader scans every check to find out. A
  new check means editing every record's config before it does anything.
- **Checks listed on each role, without bundles.** It is one less table,
  but every role repeats a long list, and a check luria adds has to be
  added to each role by hand. Bundles let a new check land once, in the
  bundle it belongs to.
- **Built-in bundles and roles that a record can extend or override.**
  A record that wrote nothing would keep working, but the bindings would
  again live in code, and "what does `prose` mean here?" would depend on
  luria's version as well as the config. A record's lint is the record's
  to state. The upgrade pays the one-time cost of writing the tables
  down.
- **Linting only the files a change touched.** It is tempting for fast
  CI, but it is unsound for every reference check. A link or citation in
  an unchanged file breaks when its target is deleted, retired or renamed
  elsewhere. The job would pass while the record is broken. Splitting by
  check over whole file sets is sound, and the fact cache ([ADR-162](ADR-162.md))
  already makes re-reading unchanged files cheap. Linting changed files
  plus every file that cites what changed may be sound using the export's
  edges. That is a separate decision, with its own argument that it
  misses nothing.
- **Status quo.** [#520](https://github.com/dmarx/luria/issues/520) stays, and the advice for hand-written pages
  keeps silently dropping a check.

## Consequences

- [#520](https://github.com/dmarx/luria/issues/520) becomes a config change. nucleation names a `pages` role with
  `prose`, and its `docs/README.md` gets its links checked again. [#521](https://github.com/dmarx/luria/issues/521),
  `docs-scan` ignoring `code.globs`, goes away with `code.globs`.
- luria's own config states that its templates get reference checks and
  not link checks, which code decides today without saying so.
- Every record's config grows by two bundles and about two roles,
  written by the upgrade. That is the price of nothing being hidden.
- Each text check must take its file set from the bindings rather than
  calling `doc_files()`. That is about ten call sites, in `doc_refs`,
  `lint`, `link_targets`, `link_refs`, `anchors`, `ref_status`, `repair`,
  `concretize` and `migrate`. Each one's output on luria's record must
  match before and after, which the parity test shows.
- `--explain` and the configuration reference need the export to carry
  the resolved bindings. That is an addition to the export schema, so it
  needs a mantle change too.
- Undecided here: whether the four agent files keep a role of their own,
  and whether `--quick` becomes an ordinary bundle the init template
  declares.
