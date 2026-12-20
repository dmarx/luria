# How to move a record onto declared status meanings

Luria used to decide what some status words meant: a document whose status
was not its scheme's `active` word was out of force, and `Proposed` and
`Deferred` were undecided. No status word has built-in meaning now ([ADR-167](../../record/decisions.d/ADR-167.md)).
A record says what its statuses mean in field groups, and the checks that
read a meaning are patterns the record declares. Two checks that used to be
built in have moved out of core, and an upgrade writes each one back as
configuration the record owns:

| built-in class, removed | upgrade | what it writes |
|---|---|---|
| `retired-citations` | `luria upgrade retired-citations` | a `scanned` role, a `citable` status group per scheme, and a reported pattern named `retired-citations` |
| `unbounded-acknowledgements` | `luria upgrade retired-premises` | a `retired` status group per scheme a `reliance` field holds, and a reported pattern named `retired-premises`, declared `acknowledgement: dated` |

Reach for this guide when you upgrade luria in a record that has documents
with statuses, and above all when the record declares `reliance:`. The
numbers below come from a copy of the nucleation record, the largest record
on luria. They are a worked example, not a requirement.

## 1. Run the citation upgrade first

```bash
luria upgrade retired-citations --dry-run
```

```bash
luria upgrade retired-citations
```

It declares the check as it was: a citation, from any file the reference
scan reads, of a document whose status is neither `active` nor one of
`also_citable`. Each `inactive-ok: CODE` becomes
`pattern-ok: retired-citations CODE`, with its scope, `until` and reason.
The run prints how many (file, code) pairs the old check reported. The
pattern's rows afterwards are the same set.

On nucleation it rewrote 11,589 directives in 7,945 files. The pattern then
reports 3,840 pairs, the same set the old check reported.

## 2. Then the reliance upgrade

Skip this step if the record has no `reliance:`.

```bash
luria upgrade retired-premises
```

It writes, on each scheme a reliance field holds, a `retired` group: the
statuses the old check read as retired, which is every word but `active`,
`Proposed` and `Deferred`. Then a pattern from the schemes that hold a
reliance field, along those fields, to a premise in that group:

```yaml
patterns:
  retired-premises:
    match: (d:THEORY|QUESTION|CLAIM|ARG|LEAD|DISTINCTION)-[:rests_on|grounds|uses|presupposes]->(p:LIT|THEORY|QUESTION|CLAIM|CASE|TERM|LEAD|DISTINCTION WHERE p.status IN retired)
    report: true
    acknowledgement: dated
```

Each variant of the alternation follows only the fields its own scheme
declares, so one pattern covers holders that declare different fields.
`acknowledgement: dated` means only a `pattern-ok` with `until <date>`
answers for a match. An undated one is reported stale, saying to give it a
date ([directives](../directives.md)).

The upgrade adds `retired-premises` to each `pattern-ok` that names a
premise its document depends on, so a dated acknowledgement goes on
answering. That is why the order matters. Before step 1, those
acknowledgements are still `inactive-ok`, and there is nothing to carry. The
upgrade refuses to run then, and says to run `retired-citations` first. On
nucleation, the wrong order would have reported 50 rows where the right one
reports 36.

**Expect new rows.** The old class reported an acknowledgement of a retired
premise that had no `until`. It never reported a dependence that nobody had
acknowledged. The pattern reports every dependence on a retired premise that
no dated acknowledgement answers for. On nucleation that is 36: 50
dependences, 14 of them acknowledged with a date. 25 of the 36 are also
`retired-citations` rows. The other 11 are dependences held only in
frontmatter and cited nowhere in the text, which no check reported before.

**Dials.** Entries naming `unbounded-acknowledgements` in `lint.fail_on`,
`mute` and `baseline` move to `retired-premises`. A `fail_on` becomes a
baseline at the pattern's count when the pattern has rows, so the build
holds where it was rather than failing on rows the class never showed. On
nucleation, `fail_on: [unbounded-acknowledgements]` became
`baseline: {retired-premises: 36}`, and the lint exits 0. Lower the number
as the rows are answered, or move the class back to `fail_on` once it is 0.

## 3. Decide what the checks should mean

Both patterns now say what luria used to mean, which is not necessarily what
the record means. These are the record's calls.

**Which statuses a citation may not lean on.** The upgraded
`retired-citations` reports a citation of anything not `citable`, `Proposed`
and `Deferred` included. Those are the pending report's business, so a
record may narrow the check to its retired statuses. This repository's own
record uses `r.status IN retired`, with `retired` holding `Superseded` and
`Rejected` on its ADR and DP schemes.

**The successor exception.** A file that cites a retired document and also
cites its successor is usually telling the history on purpose:

```text
(w:scanned)-[:CITES]->(r:... WHERE NOT r.status IN citable) WHERE NOT (w)-[:CITES]->(s)<-[:superseded_by]-(r)
```

On nucleation, adding the exception alone takes `retired-citations` from
3,840 rows to 3,750.

**What `retired` holds.** The reliance upgrade's groups hold every word but
`active`, `Proposed` and `Deferred`. On nucleation that gives:

| scheme | `retired` |
|---|---|
| CLAIM, THEORY, CASE, TERM, DISTINCTION | `Superseded`, `Rejected` |
| LIT | `Unavailable`, `Unfetched`, `Superseded`, `Rejected` |
| QUESTION | `Answered`, `Dissolved`, `Superseded` |
| LEAD | `Done`, `Dropped`, `Superseded` |

So a question that presupposes an answered question, or a lead that
presupposes a finished one, counts as resting on a retired premise. A record
may not mean that. Edit the groups to say what it does mean. The pattern
reads the group, so it follows.

## 4. Prune what then answers for nothing

Narrowing a check leaves acknowledgements answering for matches that no
longer exist. Each is reported under `stale-directives`.

```bash
luria repair --prune_stale
```

It deletes a `pattern-ok` that answers for no match, and drops a code that no
match holds from one that still answers. It re-scans afterwards and restores
every file if any pattern's matches changed. It leaves an undated
acknowledgement of a dated pattern alone, because the date is a person's to
choose, and it leaves a directive naming no declared pattern, since the name
may be a typo. On nucleation, with the successor exception added, 359
directives are stale. Prune deletes 263 of them and drops a code from 96
more.

## 5. Declare the meanings luria still supplies

Three status meanings are still built in, read from keys this upgrade
retires: the pending report's Proposed and Deferred, a scheme's
`retires_on` deciding what retires a document, and a view's `in_force=`
reading a scheme's `active` word. The `builtin-meanings` lint class names
each one a record still leans on. Run

    luria upgrade declared-meanings --dry-run
    luria upgrade declared-meanings

It writes an `undecided` status group per scheme with `pending: undecided`,
a `required_when` on each successor field that states no status rule, and
rewrites each `in_force=` call to name a group (`in_force` or
`not_in_force`) holding the same words. Every finding, report and view
reads the same before and after; a document already retired without a
successor is named, not silently changed.

## Still to come

The removal of `active`, `also_citable` and `retires_on`
([#448](https://github.com/dmarx/luria/issues/448)). Until then they still load.
