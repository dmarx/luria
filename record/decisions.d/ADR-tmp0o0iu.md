---
status: 'Proposed'
title: 'A scheme may list statuses besides active that a citation may lean on'
version: 1
tags:
- mechanism
- config
date: '2026-12-07'
summary: >-
  A scheme may declare `also_citable:`, a list of statuses besides `active`
  that a citation may lean on: settled, but not replaced (an answered
  question, a finished lead, a skimmed reading). The retired-citation check,
  `luria ack`, the acknowledged count and the stale-directive report read
  the widened set; `active` keeps its one meaning, in force, everywhere else.
  The `active` word is implied and refused if listed, as is the `retires_on`
  word, and a word the status vocabulary lacks. Rejected: a `settled:` list of
  absorbing states (it names the wrong property, since a citable state need
  not be final), widening `active` to a list (it would change every "in
  force?" question at once), and leaving it to `inactive-ok` (thousands of
  excuses for sound citations).
---

# ADR-tmp0o0iu: A scheme may list statuses besides active that a citation may lean on

## Context

The retired-citation check asks one question of a cited document: is its
status the scheme's `active` word? Anything else counts as retired, and every
citation of it wants an `inactive-ok`. That conflates two things. A decision
that is `Superseded` has been replaced, and a citation of it should say why
it still cites it. A question that is `Answered`, a lead that is `Done`, or a
reading that was `Skimmed` or is `Unavailable` has not been replaced. These
states are where such entries are meant to end up, and a citation of one is
sound.

Nucleation measured the cost. At staging on 2026-12-07 the check flagged
9,354 unexcused citation sites across 1,596 documents. Of these, 728 cite an
`Answered` question, 261 a `Skimmed` note and 157 a `Done` lead, and a few
hundred more cite readings that are `Unavailable`, `Deferred` or
`Unfetched`. An excuse written for every such citation stops being read for
the citations that need one. Nucleation's lint review traced most of its
noise to this. Its owner proposed keeping the single `active` declaration
and adding a declaration for statuses that are still safely citable,
"without them necessarily being absorbing (e.g. skimmed notes)".

## Decision

1. **A scheme may declare `also_citable:`**, a list of status words (a bare
   word is read as a list of one). It defaults to empty, so a record that
   declares nothing sees what it saw before.
2. **A document is citable** when its status is the scheme's `active` word
   or one of these. `ref_status.Doc` carries `citable` beside `active`.
3. **Only the citation apparatus reads `citable`**:
   - the `acknowledgements.lp` fact (`citable(C)`, formerly `active(C)`);
   - `flagged`, which builds the retired-citation report;
   - `acknowledged_count`;
   - `settled_codes`, which feeds the stale-directive report and
     `luria repair`;
   - `luria ack`'s refusal.

   Everything that asks "in force?" keeps reading `active`.
4. **Three declarations are refused at load**, through the same consistency
   program as the other roles:
   - a word the scheme's status vocabulary lacks;
   - the `active` word, which is implied and is not listed twice;
   - the `retires_on` word, because a replaced document is what the check
     exists to find. A citation of one is excused with `inactive-ok`.
5. **A stale directive over a citable document names its status as
   itself**: "LIT-832 is Unavailable, which its scheme lists under
   `also_citable`", not "is Active now".

## Alternatives considered

- **A `settled:` list of absorbing states.** This was the owner's first
  framing. It names the wrong property. A `Skimmed` note can still become
  `Read`, and is citable meanwhile. What the check needs to know is whether
  a citation may lean on the document, not whether the document can change.
  The owner chose citable alone.
- **`citable:` listing `active` too.** That repeats the `active` word in a
  second place, where the two can drift. The owner suggested
  `also_citable`.
- **Widening `active` to a list.** That would also change the undecided
  count, reliance, the index's in-force split and `luria new`'s default
  status. An `Answered` question is not "in force".
- **Leaving it to `inactive-ok`.** This is the status quo. At nucleation's
  size it costs thousands of directives, and it trains readers to skip them.

## Consequences

- A record that declares `also_citable` sees its existing `inactive-ok`
  directives over those statuses go stale, and `luria repair` trims them.
  Nucleation, with the declarations its lint review drafted, has 3,389
  directives naming 4,537 such codes. It should expect one large repair
  commit.
- Fired once on a real configuration ([DP-006](../principles.d/DP-006.md)): nucleation at staging,
  declaring QUESTION `Answered`, LEAD `Done`, NOTE `Skimmed`, and LIT
  `Deferred`, `Unavailable` and `Unfetched`. The flagged documents fell from
  1,596 to 1,182, and the flagged sites from 9,354 to 7,679.
- Out of scope: `reliance.py` decides what is unsettled by `active` and
  `adr_pending.UNDECIDED`, a hardcoded `("Proposed", "Deferred")`. Whether
  a citable status should count as settled there is a separate question.
- Verified by `tests/test_also_citable.py`.
