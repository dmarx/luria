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
# in `superseded_by: ADR-tmp2q8cm` (a reference field: checked, resolved, an edge
# the index and the site render), and leave its body intact. A qualifying
# note for anything the field cannot say goes in `status_note:` — prose,
# like `summary:`, so a code in it is a citation. When the
# choice stands and only a REASON was wrong, correct this body in place and
# bump `version:` below — the rule objects to silent revision, not to editing.
status: 'Proposed'

# What the index shows in place of the code. Repeat it as the body's `# ADR-tmp2q8cm:`
# heading — someone reading the file alone needs one — and `luria lint` checks
# that the two agree, because two copies of a string is a projection that drifts.
title: 'No status word has built-in meaning: a record declares what its statuses mean in field groups, and checks them with patterns'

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
- config

date: '2026-12-19'
issue: '#448'

# Optional. The issue(s) this decision came from: '#123'.

# Optional but wanted: the one-blob description the index table shows. Without
# it the table falls back to the title, which is usually too terse to browse by.
# Say what was decided AND what was rejected — the index is read far more often
# than the decision, and "why not the obvious thing" is what people come for.
# This field is prose, so it carries links like any other prose; the rest of the
# frontmatter is data and stays plain. (`origin:` on a principle is
# prose for the same reason — the generator renders it.)
summary: >-
  Core stops reading the per-scheme active, also_citable and retires_on keys. What a status means is a field group the record declares, whose name luria does not interpret; patterns and view filters may name a group; prose citations become facts; the retired-citation check becomes a pattern each record declares, with simple-substrate's successor exception; an upgrade step writes each record's current meaning into groups so no finding changes silently, and the inactive-ok directives that then excuse nothing are removed. Rejected: more special keys ([ADR-154](ADR-154.md)'s move), built-in group names luria interprets, and a built-in check with a successor exception.
influenced_by:
- ADR-056
- ADR-085
- ADR-105
- ADR-131
- ADR-135
- ADR-154
- ADR-162
- ADR-165
---

# ADR-tmp2q8cm: No status word has built-in meaning: a record declares what its statuses mean in field groups, and checks them with patterns

## Context

Every scheme names one status `active`, and core reads that word as "in
force": citable, listed among the principles in force, outside the pending
set, the target a successor must hold. `retires_on` names the status that
requires a successor, and [ADR-154](ADR-154.md) added `also_citable` because one special
word was too few. Each key bakes in the assumption that a scheme HAS an in
force status and a retired one. A reading-notes scheme (Read, Skimmed), a
question log (Open, Answered) and a lead list (Open, Done) do not fit, and
nucleation records the misfit: 11,596 `inactive-ok` directives, roughly 35
thousand of its 42 thousand citations of non-citable documents pointing at
Proposed entries, which nobody there considers wrong.

dmarx/simple-substrate ran the same corpus with no built-in status meaning.
Standing is a project-defined field; a check is a declared query. Its
`retired-in-working-documents` check flags a retired document cited from a
working document unless that document also cites one of the retired
document's successors. It found that 91% of what `retired-citations`
reports is a citation of a pending entry, and that the acknowledgements
excuse findings the declared check never makes.

## Decision

No status word has built-in meaning. The per-scheme `active`,
`also_citable` and `retires_on` keys leave core.

1. **Meaning is declared in field groups.** What a status means is a
   `groups:` entry on the status field — a named subset of its words, with
   `require: any` when the group is a pure label. Group names belong to the
   project; luria interprets none of them.
2. **Patterns and views name a group.** A pattern test may write
   `p.status IN in-force` for a declared group, and a view's document filter
   may select by one. An unknown group name is refused at load, never read
   as an empty set ([DP-015](../principles.d/DP-015.md)).
3. **Prose citations are facts.** A citation in prose is a `cites` edge,
   with a node for a file that is not a document; a path-based role marks
   the files that are working documents.
4. **Retired citations are a declared check.** The check becomes a pattern
   each record declares with `report: true`, carrying the successor
   exception. A record that declares none has no such check, and says so
   by declaring nothing.
5. **The upgrade states what was implied.** `luria upgrade` writes each
   record's current meaning into groups and patterns, so the change of
   mechanism changes no finding silently. The old keys are deprecated, then
   removed after a sunset period.
6. **Directives that excuse nothing go.** Once the declared check stops
   reporting pending citations, the `inactive-ok` directives that excused
   them are stale; `stale-directives` reports them and a fixer removes them.

7. **A feature that needs a meaning is declared, not built in.** A core
   feature that today reads `active`, `retires_on` or the hard-coded
   undecided words does not learn a group name instead: it leaves core.
   It becomes what the record declares — a view template selecting by
   group, a pattern page, a `report: true` pattern — or it reads a
   declaration the record already makes for its own reasons (the status
   field's `default:` for a new document's status, the successor field's
   `required_when` for the status that retires a document). A pending
   report, a list of principles in force and a check on retired premises
   are each a few lines of the record's configuration, and each says in
   the record's words what it selects.

Work proceeds in phases tracked in one issue: group references in patterns
and views; citations as facts; each core consumer declared instead; the
upgrade step, which writes the declarations each record needs to keep its
findings and pages; the declared retired-citation check and the directive
cleanup; removal of the old keys.

## Consequences

- A scheme with no notion of "in force" or "retired" declares nothing and
  is not misread.
- The one-word assumption stops generating acknowledgements, which is the
  workflow bug the directive count reports ([DP-016](../principles.d/DP-016.md)).
- Until the last phase, both the keys and the groups exist; the upgrade
  step keeps them saying the same thing.
- The retired-citation finding moves from a built-in class to a declared
  one, so its name and dial are the project's.

## Rejected

- **Adding more special keys** (`pending`, a second `active`): [ADR-154](ADR-154.md) was
  that move, and each key is one more assumption about every scheme.
- **Built-in group names luria interprets** (`in-force`, `retired`): the
  same assumption, renamed.
- **A per-scheme binding of luria's meanings to the record's groups**
  (`in_force: settled, undecided: open`): one table instead of three keys,
  but luria would still own the list of meanings a status can have.
- **Keeping the built-in check with a successor exception added**: the
  check would still need to know which words retire a document, which is
  the assumption this removes.
