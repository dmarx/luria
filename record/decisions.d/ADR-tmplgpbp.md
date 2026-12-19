---
# Don't copy this file by hand — run `luria new adr`, which assigns the
# identity and fills in the fields a machine can compute. WHICH identity
# depends on the scheme's `allocate` mode: `filing` (the default) takes the
# next free number on the spot, `merge` mints a temporary code that
# `luria concretize` numbers where merges serialize (ADR-049). The kinds are the
# config: every scheme, fragment directory and journal in luria.toml is one, so
# `luria new <kind>` works for a scheme the moment it is declared.
#
# Numbering is sequential and carries information (it's the order decisions were
# made). The filename is the code and nothing else; the title goes in `title:`
# below, where correcting it costs an edit rather than a rename plus every link
# (ADR-013).
#
# This frontmatter is the ONLY place these facts live. The index and the per-tag
# pages are generated from it (ADR-004) — never edit them by hand; run
# `luria index`.

# Active | Proposed | Deferred | Superseded | Rejected. Supersede when the
# CHOICE changes: set the old one to `status: Superseded`, name the successor
# in `superseded_by: ADR-tmplgpbp` (a reference field: checked, resolved, an edge
# the index and the site render), and leave its body intact. A qualifying
# note for anything the field cannot say goes in `status_note:` — prose,
# like `summary:`, so a code in it is a citation. When the
# choice stands and only a REASON was wrong, correct this body in place and
# bump `version:` below — the rule objects to silent revision, not to editing.
status: 'Active'

# What the index shows in place of the code. Repeat it as the body's `# ADR-tmplgpbp:`
# heading — someone reading the file alone needs one — and `luria lint` checks
# that the two agree, because two copies of a string is a projection that drifts.
title: 'Checking an identifier against a third party is a component a record opts into, not part of core'

# Which revision of this decision's claim you are reading. Standard frontmatter
# for every scheme, and it moves rarely here: a decision that CHANGES is
# superseded by a new one, not edited. Bump it when the same choice is restated
# more broadly — scope widened, wording generalized — and say what changed in a
# `history:` entry. Shown in the index only when it is not 1.
version: 1

# Browsing categories, pushed down onto the decision itself. One is normal; more
# than one is fine. A tag not listed in tags.yaml still works.
tags:
- mechanism
- process

date: '2026-12-19'

# Optional. The issue(s) this decision came from: '#123'.

# Optional but wanted: the one-blob description the index table shows. Without
# it the table falls back to the title, which is usually too terse to browse by.
# Say what was decided AND what was rejected — the index is read far more often
# than the decision, and "why not the obvious thing" is what people come for.
# This field is prose, so it carries links like any other prose; the rest of the
# frontmatter is data and stays plain. (`origin:` on a principle is
# prose for the same reason — the generator renders it.)
summary: >-
  The check that an `arxiv:` or `doi:` names the paper its document claims
  was baked into core. Its settings sat in `lint` and on every remote, and
  core lint opened sockets by default. It now ships as `luria-sources`, a
  package a record names under `extensions:`. Core loads it by entry point
  and gives its classes the seat core's own have. Rejected: switching the
  network default off and keeping the code, an extension that activates by
  being installed, and a plugin API wide enough to add commands to `luria`.
influenced_by:
- ADR-080
- ADR-112

---

# ADR-tmplgpbp: Checking an identifier against a third party is a component a record opts into, not part of core

<!-- inactive-ok-file: ADR-080 — the decision this one supersedes -->

## Context

[ADR-080](ADR-080.md) added a check that a document's identifier names the document. It
fetches the title behind an `arxiv:` or `doi:` from the metadata host and
compares it with the document's own `title:`. The check found real errors,
and it still does. What it cost was where it lived:

- Its settings were core's. `lint.network` was a core dial, `title_re` was a
  field on every remote, and `uris.title` was a URI core rendered.
- Core lint opened sockets by default. `network: auto` asked about every
  identifier the lockfile had no answer for, so a lint's result could depend
  on whether arXiv answered. While measuring the fact cache, arXiv returned
  400 and then 429, and nucleation's exit code flipped between runs with no
  change to the record.
- Most records never use it. The remotes luria was built around are other
  luria records, and none of them serves titles.

The maintainer's judgement was that the idea is good but should not be baked into
luria the way it is.

## Decision

The check is its own package, `luria-sources`, kept in this repository under
`extensions/luria-sources`. Core keeps a small hook for components like it,
`luria/extensions.py`:

- A record opts in by naming the component under `extensions:` in
  `luria.yaml`. The mapping under the name is the component's own settings,
  which core checks only for shape.
- Core finds the component by entry point, in the `luria.extensions` group.
  The component exposes `CLASSES` and `lint(settings) -> Report`.
- A `Report` carries the status sections, the stale directives, and the
  classes that fail without `fail_on` along with the setting that made them
  fail. Core gives these the seat its own classes have: `fail_on`,
  `baseline` and `mute` accept them, and `stale-directives` includes theirs.
- A record that names a component this environment does not provide fails
  the lint. The check it asked for did not run, and silence would read as a
  pass ([DP-001](../principles.d/DP-001.md)).
- The lockfile writer keeps any section core does not own, so the
  component's `titles` survive a `--refresh`, and core's survive the
  component's write.

What moved with the check:

| luria 2.0 | luria-sources |
|---|---|
| `lint.network` | `extensions.sources.network` |
| `remotes.X.uris.title` | `extensions.sources.titles.X.url` |
| `remotes.X.title_re` | `extensions.sources.titles.X.pattern` |
| `luria remotes --resolve` | `luria-sources resolve` |
| `source-mismatch`, `source-unchecked`, `source-ok:` | the same names, now the component's |

Core refuses to load `lint.network` and `title_re`, and each refusal names
where the key went. `luria remotes --resolve` prints the same pointer. A
leftover `uris.title` loads, because `uris` is a table of any named URI.

The check's own rules are unchanged: [ADR-080](ADR-080.md)'s comparison, [ADR-096](ADR-096.md) and
[ADR-114](ADR-114.md) on throttles, and [ADR-112](ADR-112.md)'s single writer. They are the component's
rules now.

Scope is the identifier check alone. Content pins and `remotes --check`
stay in core. They serve the remotes luria exists for, other luria records,
and the lint reads pins offline from the lockfile.

## Alternatives considered

- **Switch `network` to `never` by default and keep the code in core.** This
  removes the sockets but leaves the coupling: the dial, the remote fields
  and the lockfile section are still core's to explain and keep working, for
  a feature most records never turn on.
- **Activate a component by installing it.** Fewer keys, but then what
  checks a record depends on what happens to be installed in the environment
  running the lint. The configuration says what the record is ([DP-019](../principles.d/DP-019.md)), so a
  record names what it uses, and a missing package is an error.
- **A plugin API that also adds `luria` subcommands, config keys and
  directives.** Wider than one component needs. The component ships its own
  console script, reads its own settings from the mapping core hands it,
  and uses core's directive parser. That can widen when a second component
  needs more.
- **A separate repository.** It would also need its own CI against luria's
  `main`, and the hook would change with nothing to test it against. In this
  repository, CI runs the component's tests against the same checkout.
- **Status quo.** It keeps a networked check in every lint by default, and
  that check is the part of luria whose output varies with no change to the
  record.

## Consequences

- Core lint never opens a socket. On a record that names no component,
  nothing differs except `remotes --resolve`, which now prints a pointer.
- A record that used the check edits `luria.yaml` (the table above) and
  installs `luria-sources` wherever the lint runs. Nucleation is one such
  record. It pins luria 2.0.0, so nothing breaks before it chooses to
  upgrade, and the refusals name each edit.
- The generate action's `resolve` input installs the component and runs
  `luria-sources resolve`. By default it installs the copy in the action's
  own checkout, so the two are the same revision; `sources-pip-spec`
  overrides that.
- `luria-sources` is not published to PyPI yet. Until it is, a record
  installs it from this repository, and the refusals point there.
- CI runs the component's tests as a second step, after installing it
  editable beside luria.
