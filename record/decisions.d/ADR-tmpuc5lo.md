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
# in `superseded_by: ADR-tmpuc5lo` (a reference field: checked, resolved, an edge
# the index and the site render), and leave its body intact. A qualifying
# note for anything the field cannot say goes in `status_note:` — prose,
# like `summary:`, so a code in it is a citation. When the
# choice stands and only a REASON was wrong, correct this body in place and
# bump `version:` below — the rule objects to silent revision, not to editing.
status: 'Proposed'

# What the index shows in place of the code. Repeat it as the body's `# ADR-tmpuc5lo:`
# heading — someone reading the file alone needs one — and `luria lint` checks
# that the two agree, because two copies of a string is a projection that drifts.
title: 'Rendering and linting are independent: the lint reads sources, and luria index --verify checks the rendering'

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
- ci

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
  Proposed. `luria lint` renders nothing. `luria index --verify` renders every view in memory, writes nothing, and reports what only the rendering can show: a template that fails, a hand-written file in a view directory, a dead fragment link, and the classes retired-transclusions and view-drift, under the lint's fail_on, mute and baseline. The generate action runs it by default, on a branch with no view written and on the default branch after the views are, so the rendering's checks still run before merge. Rejected: keeping rendering in lint, checking the rendering only when views are written, and a separate render command.
influenced_by:
- ADR-163
- ADR-tmphxsth
---

# ADR-tmpuc5lo: Rendering and linting are independent: the lint reads sources, and luria index --verify checks the rendering

## Context

`luria lint` rendered every view and report, for checks that read the rendering: a template that does not render, a hand-written file in a view directory, a fragment link into a view, a retired document transcluded, and a pinned view that drifted. [ADR-163](ADR-163.md) kept it that way. Its reason: rendering had become cheap, and the checks would otherwise report only after merge, since on a branch the generate action writes no view.

The lint and the rendering are two things. The lint asks whether the sources are right. The rendering is the generator's job, and whether its output is sound is a question about the generator's inputs and templates. Packaged together, every lint pays for a render, a lint that only touched sources fails on a template, and the quick lint ([ADR-tmphxsth](ADR-tmphxsth.md)) had to define itself by subtracting rendering.

## Decision

**The lint reads sources and renders nothing. What only the rendering can show is `luria index --verify`'s.**

`luria index --verify` renders every view and report in memory, in one pass ([ADR-163](ADR-163.md)), and writes nothing. It reports:

- **violations** (exit 1): a template that does not render, a hand-written file in a view directory ([ADR-021](ADR-021.md)), and a fragment link that reaches no heading and no `id`, or only an `<a name=>`;
- **two status classes**: `retired-transclusions` and `view-drift`. They are under the same `lint.fail_on`, `lint.mute` and `lint.baseline` as the lint's classes, so a record's settings for them keep their meaning. The dials are validated once, by the lint.

**The workflow runs both, independently** ([DP-019](../principles.d/DP-019.md)). The generate action runs `--verify` by default (`verify: "true"`). On a pull request (`views: "false"`) it renders in memory with no view written, so the rendering's checks still run before merge, answering [ADR-163](ADR-163.md)'s objection. On the default branch it runs after the views are written. The lint action runs the lint and nothing else.

The code follows the split: `luria/view_checks.py` holds the three render checks and the two classes, and `lint.RENDER_CLASSES` names the classes. Neither `luria lint` nor `--quick` calls the renderer.

A baseline on a rendering class is not reported "clear" by the lint, which never computes it. Only the verify can say it is.

## Alternatives

- **Keep rendering in lint** ([ADR-163](ADR-163.md)'s position). Rejected: it packages the generator's checks with the source checks, and the reason given for it is met by running the verify on the pull request.
- **Render checks only when `luria index` writes**, on the default branch. Rejected: a broken template would merge clean and fail the job after it. That is the failure [ADR-163](ADR-163.md) named.
- **A separate `luria render` command.** Rejected: `luria index` is the command that renders, and `--check` already lives there as the staleness question. `--verify` is the soundness question beside it.

## Consequences

- A workflow that runs only the lint action no longer checks the rendering. One that uses the generate action, as the recommended workflow does on both branch and trunk, gets the verify by default. This is a change of behaviour for callers that built their own workflow from `luria lint` alone; the changelog says so.
- On the default branch the generate job renders twice: once to write and once to verify. The lint no longer renders, so a pipeline renders as often as before.
- The split costs compute, and the fact cache recovers most of it ([ADR-162](ADR-162.md)). Each command is its own process, and each ran the reference scan and the clingo solves. Those are now kept in the fact cache under a key over all their inputs, so the second command reads them. On nucleation, warm, after a one-file edit as a pull request makes, the verify takes 51 s and the lint 75 s: 126 s together. That compares with 148 s before the results were shared and 116 s for the old combined lint. Between them they report exactly what the old lint did: every one of its 9,040 output lines, plus the verify's verdict.
- `tests/test_one_render.py` pins that a lint renders nothing and a verify renders once. `tests/test_view_checks.py` pins that the verify:
  - reports its classes and enforces `fail_on` on them;
  - fails a broken template;
  - writes nothing.

  It also pins that the lint neither reports a rendering class nor calls one clear.
