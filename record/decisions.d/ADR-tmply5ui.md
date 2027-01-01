---
# Don't copy this file by hand — run `luria new adr`, which assigns the
# identity and fills in the fields a machine can compute. WHICH identity
# depends on the scheme's `allocate` mode: `merge` (the default) mints a
# temporary code that `luria concretize` numbers where merges serialize
# (ADR-049), `filing` takes the next free number on the spot. The kinds are the
# config: every scheme, fragment directory and journal in luria.toml is one, so
# `luria new <kind>` works for a scheme the moment it is declared.
#
# Numbering is sequential and carries information (it's the order decisions were
# made). The filename is the code and nothing else; the title goes in `title:`
# below, where correcting it costs an edit rather than a rename plus every link
# (ADR-013).
#
# This frontmatter is the ONLY place these facts live. The index and the per-tag
# pages are generated from it (ADR-004) — never edit them by hand; mantle
# rebuilds them on the default branch.

# Active | Proposed | Deferred | Superseded | Rejected. Supersede when the
# CHOICE changes: set the old one to `status: Superseded`, name the successor
# in `superseded_by: ADR-tmply5ui` (a reference field: checked, resolved, an edge
# the index and the site render), and leave its body intact. A qualifying
# note for anything the field cannot say goes in `status_note:` — prose,
# like `summary:`, so a code in it is a citation. When the
# choice stands and only a REASON was wrong, correct this body in place and
# bump `version:` below — the rule objects to silent revision, not to editing.
status: Proposed

# What the index shows in place of the code. Repeat it as the body's `# ADR-tmply5ui:`
# heading — someone reading the file alone needs one — and `luria lint` checks
# that the two agree, because two copies of a string is a projection that drifts.
title: 'A title does not cite a code'

# Which revision of this decision's claim you are reading. Standard frontmatter
# for every scheme, and it moves rarely here: a decision that CHANGES is
# superseded by a new one, not edited. Bump it when the same choice is restated
# more broadly — scope widened, wording generalized — and say what changed in a
# `history:` entry. Shown in the index only when it is not 1.
version: 1

# Browsing categories, pushed down onto the decision itself. One is normal; more
# than one is fine. A tag not listed in tags.yaml still works.
tags:
- record
- load-bearing

date: '2027-01-01'

# Optional. The issue(s) this decision came from: '#123'.
issue: '#000'

# Optional but wanted: the one-blob description the index table shows. Without
# it the table falls back to the title, which is usually too terse to browse by.
# Say what was decided AND what was rejected — the index is read far more often
# than the decision, and "why not the obvious thing" is what people come for.
# This field is prose, so it carries links like any other prose; the rest of the
# frontmatter is data and stays plain. (`origin:` on a principle is
# prose for the same reason — the generator renders it.)
summary: >-
  A code is how an address is displayed today, and may change; a title is what a document is called. So luria new and the lint both refuse a title that cites one, the repair never links the heading that copies the title, and a code in backticks passes as a mention. Scheme documents only; journal titles are left alone. Rejected: linking or unlinking codes so that title and heading agree.
---

# ADR-tmply5ui: A title does not cite a code

## Context

[#393](https://github.com/dmarx/luria/issues/393) reported a loop. A claim's title named two other claims. The
repair linked those codes in the body heading, could not link them in
`title:`, and the lint then failed because the two no longer agreed. Nothing
in the three steps said what was wrong, and the filer could not avoid it.

`luria new` had since begun refusing such a title, giving that loop as the
reason. A title edited by hand, or written by a tool, still went through it.

## Decision

**A title does not cite a code.** A code is display: it is how a document's
address is written today, and it should be treated as something that may
change. [ADR-049](ADR-049.md)'s temporary codes change by design, and a migration changes
numbered ones. A title is what the document is called, and it is copied to
places nothing rewrites.

- `luria lint` reports a scheme document whose `title:` cites one of this
  project's codes or a remote's, as a violation, and says to put it in words.
- `luria new` refuses the same titles, by the same function, for the same
  reason.
- The repair never links the heading that copies `title:`, so it can no
  longer make the two disagree.
- A code in backticks is a mention and passes, as it does elsewhere. An issue
  number is not a code, and passes.

Journal entries are left alone. Their titles are not compared with a heading,
and existing ones cite codes: 71 in nucleation, 2 in luria and 1 in mantle
when this was written. No scheme document in those three records did.

## Alternatives considered

- **Skip the heading when linking, and allow the title.** [#393](https://github.com/dmarx/luria/issues/393)'s own
  proposal. It ends the loop and keeps a title that goes stale when the code
  does.
- **Compare title and heading with links stripped.** Accepts a linked heading
  beside a plain title, and has the same fault.
- **A warning class.** The remedy is always the same and always the
  author's, and no existing document is affected, so there is nothing for a
  baseline to hold.

## Consequences

- A record with a scheme document whose title cites a code fails `luria lint`
  until the title is reworded. The citation belongs in the body or in a
  reference field, where it is linked and checked.
