# How to move a record onto declared status meanings

Luria used to decide what some status words meant. A document whose status
was not its scheme's `active` word was out of force, `Proposed` and
`Deferred` were undecided, and `retires_on` named the word that retired a
document. No status word has built-in meaning now ([ADR-167](../../record/decisions.d/ADR-167.md)). A record
says what its statuses mean in status groups, and the checks that read a
meaning are patterns the record declares.

A record that still names one of the old keys fails to load, and the error
says what to write instead:

| old | what the record declares instead |
|---|---|
| `schemes.X.active` | a status group holding the words in force, named where a view or pattern reads it |
| `schemes.X.also_citable` | a `citable` status group, read by a `retired-citations` pattern |
| `schemes.X.retires_on` | the successor reference's `required_when: {status: [...]}` |
| `docs('X', in_force=True)` in a view | `docs('X', group={'status': 'in_force'})`, with the group declared |
| `pending:` unset | `pending: undecided`, with an `undecided` group on each scheme |

## The quick way: upgrade on the 2.2.x branch first

The `2.2.x` branch is the last luria that reads the old keys, and it ships
the upgrades that write each declaration from them. Run them there, then
move to the current release:

```bash
pip install 'luria @ git+https://github.com/dmarx/luria@2.2.x'
luria upgrade retired-citations
luria upgrade retired-premises      # only with `reliance:`
luria upgrade declared-meanings
```

Run them in that order: `retired-premises` refuses to run while
`inactive-ok` directives remain. Each takes `--dry-run`. On 2.2.x,
`luria lint`'s `builtin-meanings` class names each meaning the record
still leans on, and is empty once they have run. The keys themselves are
still in the config afterwards, and the current release refuses them.
Delete `active`, `also_citable` and `retires_on` from every scheme; the
groups and rules the upgrades wrote now say what they said.

**Install from the branch, not from a release.** The `2.2.x` branch is
2.2.0 plus one fix, and no PyPI release carries it:

- **2.2.0** has the upgrades, but its `retired-citations` loses its own
  config write when `luria.yaml` holds `inactive-ok` directives and is
  scanned. It still prints "wrote luria.yaml". Running it a second time
  writes what the first run lost.
- **2.2.1** failed to publish.
- **2.2.2** on PyPI was built from `main` after 2.3.0, so it has no
  upgrades at all. The version number is misleading.

The fix is commit `a306c3de`, if you would rather pin it than the branch.

## By hand

The sections below write each one by hand. The numbers come from a copy of
the nucleation record, the largest record on luria. They are a worked
example, not a requirement.

## 1. The citation check

Declare the check as a reported pattern, with the role and groups it reads:

```yaml
roles:
  scanned:
    scanned: true    # every file the reference scan reads
schemes:
  ADR:
    fields:
      status:
        groups:
          citable: {tags: [Active]}    # the old `active` and `also_citable` words
patterns:
  retired-citations:
    match: (w:scanned)-[:CITES]->(r:ADR WHERE NOT r.status IN citable)
    report: true
```

List every scheme in `r:` (`r:ADR|DP`), each with its own `citable` group.
Each `inactive-ok: CODE` becomes `pattern-ok: retired-citations CODE`, with
the same scope, `until` and reason. An `inactive-ok` left behind is reported
under `stale-directives`, because it answers for nothing now. On nucleation
the old check's 3,840 (file, code) pairs were the pattern's rows, and 11,589
directives in 7,945 files were rewritten.

## 2. The reliance check

Skip this if the record has no `reliance:`. On each scheme a reliance field
holds, declare a `retired` group, then a pattern along those fields:

```yaml
patterns:
  retired-premises:
    match: (d:THEORY|CLAIM)-[:rests_on|uses]->(p:CLAIM|TERM WHERE p.status IN retired)
    report: true
    acknowledgement: dated
```

Each variant of an alternation follows only the fields its own scheme
declares, so one pattern covers holders that declare different fields.
`acknowledgement: dated` means only a `pattern-ok` with `until <date>`
answers for a match; an undated one is reported stale, saying to give it a
date ([directives](../directives.md)). Add `retired-premises` to each
`pattern-ok` that names a premise its document depends on, so a dated
acknowledgement goes on answering.

**Expect new rows.** The old class reported an acknowledgement of a retired
premise that had no `until`. It never reported a dependence that nobody had
acknowledged; the pattern reports every one no dated acknowledgement answers
for. On nucleation that is 36. A dial naming `unbounded-acknowledgements` in
`fail_on`, `mute` or `baseline` names `retired-premises` instead; a baseline
at the pattern's count holds the build where it was.

## 3. The pending report and the successor rule

```yaml
pending: undecided
schemes:
  ADR:
    fields:
      status:
        groups:
          undecided: {tags: [Proposed, Deferred]}
    references:
      superseded_by:
        required_when: {status: [Superseded]}    # was `retires_on: Superseded`
```

Unset, the pending report selects nothing and says why. A scheme without
the group is named as not covered. A successor field with no status rule
retires nothing. `luria new` starts a document with no template at the
first word of its `undecided` group, or at its vocabulary's first word.

## 4. Views that read `in_force=`

Declare the group and name it:

```yaml
schemes:
  DP:
    fields:
      status:
        groups:
          in_force: {tags: [Active]}
```

```jinja
{% for p in docs("DP", group={'status': 'in_force'}) %}
```

`in_force=False` is a group holding every other word. On nucleation, two
view templates needed this. All 94 rendered views were byte-identical
afterwards.

## 5. Decide what the checks should mean

The declarations above say what luria used to mean, which is not
necessarily what the record means. These are the record's calls.

**Which statuses a citation may not lean on.** A `citable` group of the old
`active` word reports a citation of `Proposed` and `Deferred` documents too.
Those are the pending report's business, so a record may narrow the check to
its retired statuses. This repository's own record uses
`r.status IN retired`, with `retired` holding `Superseded` and `Rejected`.

**The successor exception.** A file that cites a retired document and also
cites its successor is usually telling the history on purpose:

```text
(w:scanned)-[:CITES]->(r:... WHERE NOT r.status IN citable) WHERE NOT (w)-[:CITES]->(s)<-[:superseded_by]-(r)
```

On nucleation, adding the exception alone takes `retired-citations` from
3,840 rows to 3,750.

**What `retired` holds.** Every word but the in-force and undecided ones
makes a question that presupposes an answered question count as resting on
a retired premise. A record may not mean that. Edit the groups to say what
it does mean. The pattern reads the group, so it follows.

## 6. Prune what then answers for nothing

Narrowing a check leaves acknowledgements answering for matches that no
longer exist. Each is reported under `stale-directives`.

```bash
luria repair --prune_stale
```

It deletes a `pattern-ok` that answers for no match, and drops a code that
no match holds from one that still answers. It re-scans afterwards and
restores every file if any pattern's matches changed. It leaves an undated
acknowledgement of a dated pattern alone, because the date is a person's to
choose. On nucleation, with the successor exception added, 359 directives
were stale. Prune deleted 263 of them and dropped a code from 96 more.
