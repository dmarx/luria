# CLI reference

One binary, `luria`, dispatching to plain functions. Every command takes
`--help`. Flags are shown GNU-style; the CLI (python-fire) also accepts
`--flag=value` and positional forms.

| command | one line |
|---|---|
| [`luria init`](#luria-init) | scaffold a record into a repository |
| [`luria config`](#luria-config) | write a starting `luria.yaml`, without scaffolding |
| [`luria new`](#luria-new) | file a new entry of any configured kind |
| [`luria relate`](#luria-relate) | write a relation into an existing document |
| [`luria repair`](#luria-repair) | write every mechanical source repair |
| [`luria index`](#luria-index) | render every generated view |
| [`luria link`](#luria-link) | turn bare codes and wikilinks into links |
| [`luria lint`](#luria-lint) | enforce the record's invariants |
| [`luria ack`](#luria-ack) | acknowledge an unresolved code, from the scan |
| [`luria reports`](#luria-reports) | write the status reports |
| [`luria collect`](#luria-collect) | assemble fragments into their target |
| [`luria release-notes`](#luria-release-notes) | print a version's changelog section, for its release page |
| [`luria concretize`](#luria-concretize) | give temporary codes real numbers |
| [`luria unconcretize`](#luria-unconcretize) | give a document's number back, as a temporary code |
| [`luria remotes`](#luria-remotes) | inspect and verify foreign references |
| [`luria migrate`](#luria-migrate) | execute a rename/move spec |
| [`luria site`](#luria-site) | stage the record as a publishable site |
| [`luria export`](#luria-export) | write the record as a SQLite database, for querying |
| [`luria upgrade`](#luria-upgrade) | carry a record across a version boundary |

## luria init

```
luria init [INTO] [--issue-url URL] [--schemes S] [--journals J]
           [--config FILE] [--dry-run]
```

Scaffolds the default record — templates, stubs, tag vocabulary, principle
seeds, a docs index, a `CLAUDE.md`, each fragment directory's target file
(`CHANGELOG.md`, with the marker `luria collect` inserts at), and CI
workflows — into `INTO` (default: the project root, found via `luria.yaml`,
then `.git`). The docs index and `CLAUDE.md` are planned from the config:
`CLAUDE.md` sends a reader to the design principles only where a scheme
renders them. A fresh record, after `luria index`, lints with no findings.

- Existing files are **always skipped**, never overwritten; each is
  reported. Re-running on a grown project is safe.
- `--issue-url` seeds `issue_url` in the scaffolded `luria.yaml`; append
  `{n}` yourself or let init place it. **Left out, it is inferred from the
  `origin` remote** — `git@github.com:acme/widgets.git` becomes
  `https://github.com/acme/widgets/issues/{n}`, and init says so as it goes.
  That one value also gives `site` its title, its Pages URL and the
  base a link falls back to, so a repository with a remote needs no
  configuration at all. GitHub and GitLab are recognised; any other host
  infers nothing, because a wrong issue URL renders a broken link on every
  entry that carries an issue.
- `--schemes` and `--journals` add families to the shipped shape, for a
  project that wants the defaults plus a little:

  ```console
  $ luria init --schemes "RFC,SPEC:document" --journals "incidents:day"
  ```

  Each entry is `NAME` or `NAME:kind` — `index` or `document` for a scheme
  ([which one?](modeling.md#index-or-document)), `year`, `month` or `day` for
  a journal. Paths follow the prefix, so `RFC`
  gives `record/rfcs.d` rendered into `docs/rfcs`; rename them afterwards if
  the family is better called something other than what its codes spell.

  The shorthand is an argument, not a stored format: what it writes is the
  ordinary commented table, so nothing reads it back and the config looks
  like every other project's. It is additive — the template's own ADR and DP
  tables stay, which is what keeps them alive given that a declared family
  replaces the shipped one whole. Removing a default means deleting a table.
- `--config FILE` scaffolds from your own `luria.yaml` instead of the
  shipped one — this is how you init a record with no ADR scheme at all,
  rather than one with an extra family. Refused if a `luria.yaml` already
  exists (merge by hand instead), as are `--schemes`/`--journals`: where a
  config exists the shape is declared, and a flag should not edit it.
- `--dry-run` prints the plan and writes nothing.

## luria config

```
luria config [INTO] [--schemes S] [--journals J] [--issue-url URL] [--stdout]
```

Writes the `luria.yaml` that `luria init` would have written, and stops.

The shorthand covers the two things projects usually vary. A project that also
wants a different directory, a narrowed status vocabulary or a tag group has to
edit the config — and editing it *after* a scaffold means moving directories
the first run already created. This is the order that avoids that:

```console
$ luria config --schemes "RFC,SPEC:document"
luria.yaml

Edit it, then `luria init` to scaffold the shape it declares.
$ $EDITOR luria.yaml
$ luria init
```

- Takes the same `--schemes`, `--journals` and `--issue-url` as `init`, and
  infers the issue URL from the `origin` remote the same way.
- **Refuses to overwrite.** A config that exists has already started.
- `--stdout` prints instead of writing, which also works where a config
  exists — looking is not writing.

## luria new

```
luria new [KIND] [--title T] [--status S] [--summary S] [--tags a,b]
          [--influenced_by ADR-1,ADR-2] [--body TEXT] [--name N]
luria new [KIND] --draft FILE
```

Files one new entry and prints its path. `luria new --help` lists the
kinds this record scaffolds and the flags each one takes, read from
`luria.yaml`; `luria new KIND --help` shows one. `KIND` is any name the
project's `luria.yaml` gives the machinery, lower-cased:

- a **scheme** prefix (`adr`, `rfc`, …) — scaffolds the next document from
  the scheme's `_template.md`, with the number allocated (or a temporary
  code minted, if the scheme allocates on merge) and today's date stamped;
- a **journal** name (`devlog`, `incidents`, …) — creates
  `dir/yyyy/mm/dd/hhmmss.md` stamped with the current time;
- a **fragment** directory's short name (`changelog` for
  `record/changelog.d`) — creates a timestamped fragment, or a named one
  with `--name`;
- `migration` — scaffolds a numbered migration spec in
  `record/migrations.d/`.

With no `KIND` and exactly one journal configured, the journal is the
default — `luria new --title "…"` is the cheapest possible filing. The
field flags (`--title`, `--status`, `--summary`, `--tags`,
`--influenced_by`) pre-fill the scaffolded frontmatter; `--influenced_by` is
written as the list of codes the index reads, and a scheme's own declared
reference fields are accepted by name the same way. `--body TEXT` hands over
the prose: it replaces the template's body below the `# CODE: title` heading
of a scheme document, the placeholder paragraph of a journal entry, or the
whole of a fragment. The heading stays luria's — it is derived from the
title — so a body that opens with one has it dropped rather than doubled.

`--draft FILE` files what a tool wrote instead of flags: one draft object
(`{"scheme": "ADR", "title": …, "tags": […], "summary": …,
"influenced_by": […], "body": …}`) or a `luria-drafts` document holding several
(`{"format": "luria-drafts", "drafts": […]}`), which is what strata-g's
*Record — luria drafts (JSON)* export writes for the entries drafted on its
canvas. Each draft files into the kind its `scheme` names, with the same
validation the flags get — a key the scheme has no opinion about is refused
by name — and one path is printed per draft. The generated view of your own config lists every
kind your project accepts (see [the record](record.md) for this one).

## luria relate

```
luria relate SOURCE FIELD TARGET
luria relate --draft FILE
```

Writes one relation into a document that already exists: `TARGET` joins
`FIELD` of the document `SOURCE` names, and the path is printed. The edit
is one line in the frontmatter; the form's comments and every other field
stay as they were.

- `FIELD` is a relation the source's scheme reads: `influenced_by`, the
  successor field (`superseded_by` unless the scheme renames it), or any
  field declared under the scheme's `references:`. A prose mention is not
  a field, so `cites` is refused by name.
- `TARGET` has to resolve — a local code, or a remote one where the field
  allows any scheme — and has to be of the scheme a typed field names.
  An unresolvable code is refused, not written.
- A relation already present is reported, never duplicated. A scalar
  field already set to something else is refused rather than replaced.
- Naming the successor on a document still in force says so: the status
  is yours to set, and the lint will ask for it.
- A declared converse is not written here; `luria repair` completes it,
  as for every other one-sided relation, and the command says so.

`--draft FILE` reads the `relations` list of a `luria-drafts` document
(`{"source": …, "field": …, "target": …}` by code) — the shape a canvas
exports for a relation drawn between two filed documents — and files each
entry in turn.

## luria repair

```
luria repair [--prune_stale]
```

Writes every mechanical repair to the sources — each one a state the lint
reports with this command as its remedy: bare codes in prose become links
(what `luria link --fix` does, over every file), a journal entry filed
without `created:` gets the timestamp its path already implies, and a
configuration reference Luria no longer renders here is removed. Prints
what changed. Idempotent: a second run changes nothing.

Repairs are a command apart from the views because they land in a
different place. A repair touches only the files a branch itself authored,
so the generate action commits it onto the branch, where the review reads
it; a view is a shared file every branch would rewrite, so it is committed
on the default branch only.

`--prune_stale` adds the one repair that only runs when asked
([ADR-138](../record/decisions.d/ADR-138.md)). It removes the codes in `unresolved-ok` and `mention-ok`
directives (and in an `inactive-ok`, which answers for nothing now) that answer for no site, and deletes a directive
left naming nothing. That includes the directives the default leaves, whose
citation may have moved. It does the same for `pattern-ok`: a directive
that answers for no match is deleted, and a code no match holds is dropped
from one that still answers. That is what narrowing a declared check leaves
behind. A `pattern-ok` naming no declared pattern is left, since it may be a
typo of one. Removing them changes no finding, and the repair checks
this. It re-scans after writing, and if any citation's standing or any
pattern's matches changed it restores every file and fails. A malformed or
expired directive is never touched.

Every flag can also be set in `luria.yaml`, so the repair CI runs uses it
without the workflow passing it:

```yaml
repair:
  prune_stale: true
```

All flags are off by default. One given on the command line overrides its
key for that run: `--noprune_stale` turns it off.

## luria index

```
luria index [--check | --verify]
```

Renders every generated view from the sources: scheme indexes and tag
pages (or the single concatenated page for `render = "document"` schemes),
journal books, the status reports, the record and configuration reference
pages, and the README badge region. Also deletes orphaned files from view
directories. Writes views only; the sources are `luria repair`'s.

A file that mantle's publication binds (`views.yaml` `files:`) is mantle's
to write, so `luria index` leaves it alone ([ADR-171](../record/decisions.d/ADR-171.md)). It doesn't write
the file, `--check` doesn't report it stale, and it isn't swept as an
orphan. A value-page binding's directory is swept by mantle instead. luria
reads only where each binding's file lands, and a value's page there is
linked as a luria view's would be.

`--check` writes nothing and exits non-zero if any committed view differs
from what would be generated, a file sits in a view directory the generator
never wrote, or the README's generated region has drifted — the one
staleness check there is, run by the generation job on the default branch
right after it regenerates. `luria lint` asks no staleness question, so it
runs on a branch as it is. (Views listed in `.gitignore` are exempt: an
uncommitted view cannot be stale.)

`--verify` renders every view in memory, writes nothing, and reports what
only the rendering can show. Rendering and linting are independent:
`luria lint` reads sources and renders nothing, so these are checked here.
Violations (exit 1):

- a template that does not render;
- a hand-written file in a view directory ([ADR-021](../record/decisions.d/ADR-021.md));
- a fragment link that reaches no heading and no `id`, or only an
  `<a name=>` a published site cannot scroll to.

Two status classes, under the same `lint.fail_on`, `lint.mute` and
`lint.baseline` as the lint's: `retired-transclusions`, a template
carrying a retired document's text into a view, and `view-drift`, a pinned
view that no longer matches what was endorsed. The generate action runs
`--verify` by default (`verify: "true"`): on a branch with no view
written, and on the default branch after the views are.

## luria link

```
luria link [PATHS…] [--fix] [--links-only]
```

Spells out what the record left implicit, in three places: link text,
the far side of a relation, and a relation stated in prose but missing
from frontmatter.

**Links.** Finds every linkable reference in the given files (default:
every non-generated markdown file the record knows about): bare codes
(`ADR-012`, `DP-3`), temporary codes, remote codes (`LU-ADR-013`),
issue numbers, and `[[wikilinks]]`. Prints per-file counts; with `--fix`,
rewrites them into links whose relative targets are computed *for the
directory where each piece of prose ultimately renders* — which is why
hand-writing targets is the one thing the workflow forbids.

References inside backticks, fences, existing links, HTML comments, and
frontmatter (except designated prose fields) are left alone.

**Back-references.** A reference field may declare its `converse` — the
field holding the same relation read backwards:

```yaml
schemes:
  LIT:
    references:
      extends:
        scheme: LIT
        many: true
        converse: extended_by
      extended_by:
        scheme: LIT
        many: true
        converse: extends
      compared_against:
        scheme: LIT
        many: true
        converse: compared_against
```

A relation naming *itself* is what symmetry is, so there is one rule and
not two. The author states the relation once, on whichever document they
were holding, and every reader gets the other reading by querying: the
site lists it on the far document's page, and `luria export` answers it as
`WHERE target = ...`. Nothing writes the converse into the other document
([ADR-174](../record/decisions.d/ADR-174.md)). An edge stored on both documents is the
`duplicate-relations` finding, and `luria repair` drops the copy in the
document whose code sorts later.

**Completion is opted into.** A relation declared `complete: true` is
written on both documents, for a record whose readers open the files
themselves. `--fix` writes the side that is missing, in either direction,
and one side holding it alone is the `one-sided-relations` finding. The
rest of this section is about complete relations. A directed pair with a
`derived` side cannot be complete, because that side is never stored.

A relation with **no declared converse is left entirely alone** — nothing
written, nothing reported. Its reverse edge would be a guess, and a guess
in the record is worse than an absence, because an absence looks like one.

**Adding and removing are both propagated.** A one-sided pair means one of
two opposite things — somebody wrote the relation and the other side has
not caught up, or somebody *deleted* it and the other side is stale — and
the working tree holds neither answer. Which side changed since the last
commit does, so `--fix` reads it from git:

| since HEAD | `--fix` does |
|---|---|
| a side gained the relation | writes it to the other side |
| a side lost it | removes it from the other side |
| one side gained while the other lost | nothing — reports the conflict |
| nothing changed | writes the missing side |

The last row is what a corpus predating the fixer needs. It can read a
deletion wrong when that deletion was committed before `--fix` ran, and it
is self-correcting: delete it once more and the deletion *is* a change.
With no repository or no commit yet, every relation reads as added, which
is right for a document git has never seen.

**`--fix` never makes `luria lint` worse.** The fixer edits frontmatter and
frontmatter is what the contract judges, so a repair can move a document
from satisfying its scheme to violating it — a back-reference added into a
field group that permits only one of two fields, or a stale one removed out
of a field the document's status requires. Any repair that would introduce a
*new* violation is not applied; the pair stays one-sided and the finding
says which two rules disagree. A document already in breach elsewhere still
gets its back-references, or one unrelated mistake would freeze every
relation it stands in.

The one thing `--fix` will not touch is a contradiction: a document naming
another in both directions of one pair, two documents each claiming to
come first, or a relation withdrawn on one side and asserted on the other
in the same working tree. Nothing is missing there — two incompatible
things are present, and the data does not say which was meant.

Completion reads every document of a scheme, because that is what
"missing" is defined against, so `PATHS` narrows the linking only.
`--links-only` skips it entirely — the behaviour `--fix` had before
completion existed, for a run that must touch nothing but link text.

**Stated relations.** A relation stated in the body with a `ref::`
directive, `<!-- ref::extends: RFC-007 -->`, and missing from this
document's frontmatter is the `unrecorded-relations` finding; `--fix` writes
it into the field, and the completion above then writes the far side. The
`[[extends::RFC-007]]` shorthand expands to a link plus that statement. For
a field declared `explain: stated`, a citation with no statement is
`unannotated-relations`, and `--fix` writes the statement after it. The
reverse gap, a relation the body never explains, is reported and not fixed,
because the explanation is prose. See
[relations](how-to/relations.md#7-state-the-relation-where-you-explain-it).

## luria lint

```
luria lint [--quick]
```

The contract, in two halves.

**Violations** (exit 1), each with the file and line:

- a scheme document without frontmatter, `status:`, `title:`, or `tags:`;
  a status outside the vocabulary (`Active`, `Proposed`, `Deferred`,
  `Superseded`, `Rejected`; a note still riding in `status:` rather
  than in `status_note:`; `Superseded` with no `superseded_by:`, or
  `Active` with one) or undeclared in the scheme's vocabulary; a missing
  field the scheme `requires`, or one its `required_when` demands at the
  status the document is at; a field written where its `forbidden_when`
  forbids it; a `title:` disagreeing with the body heading
- a constraint the scheme declares, broken: tag-group rules
  (`exactly-one`, `at-most-one`, `excluded_by`), a field group's
  `at-least-one`, a value outside a closed vocabulary, a reference field
  holding something that is not a resolvable code of the scheme it names,
  or a field marked `unique` whose value appears on a second document of the
  same scheme
- a `version:` above 1 with no `history:`, or history that ends on a
  different version than the document claims
- a journal entry with no derivable `created:`, or filed at a path its
  timestamp says is wrong
- a number collision inside a scheme, an alias two documents both claim,
  or a code on the reserved `tmp` prefix
- a bare code or unexpanded wikilink that `luria link --fix` would rewrite,
  or a wikilink that resolves to nothing
- a docs page missing from the docs index (`docs/README.md`)
- `luria.yaml` naming a warning class that does not exist in `fail_on` or
  `mute`, or the same class in both

**Warnings**, printed but passing — each is a judgement call, surfaced with
its acknowledgement route (see [directives](directives.md)). A row lists
what it found beneath it, `path:line` for each unacknowledged site, so
fixing one needs no second command; `pending-documents` alone is a headline,
with its table in `luria reports`. The [reports](reports/reference-status.md)
add the narrative and say how many sites are already acknowledged:

`unresolved-codes` · `foreign-temp-codes` ·
`unresolved-citations` ·
`hand-written-urls` · `broken-targets` · `remote-drift` ·
`inert-status` ·
`legacy-spellings` · `split-codes` · `narrow-titles` · `stale-directives` ·
`template-drift` · `broken-chains` · `one-sided-relations` ·
`duplicate-relations` ·
`unbound-relations` · `unbound-lines` ·
`unrecorded-relations` · `unannotated-relations` ·
`unexplained-relations` · `bad-annotations` ·
`spent-upgrades` · `pending-documents` · `unlinted-files` ·
`workflow-temp-codes` · `unlinked-site` · `undescribed-schemes` ·
`load-bearing`

plus the classes of any [extension](#extensions) the record names, and
one per pattern the record declares with `report: true`, named after the
pattern. A citation of a document that is not in force is one of those:
`retired-citations` in a record that declares it ([ADR-167](../record/decisions.d/ADR-167.md)), as
`luria init` does.

Any of those class names listed in `lint.fail_on` fails the build
instead. Only unacknowledged findings ever reach a class, so
acknowledgements keep working under enforcement.

**`--quick`** runs the checks that read one document at a time, and the
two status classes whose finding at a site depends only on the citing
file and the documents it names: `unresolved-codes` and
`foreign-temp-codes`. It skips what reads further: every other status
class, reported patterns — a declared `retired-citations` among them —
and extensions. A
`fail_on` or `baseline` on one of the two is enforced; on any other
class it is not. It is the check for every commit, and the full lint is
the one that gates a merge. Its verdict says what it did not check, so a
quick pass never reads as a full one. On nucleation's 14,000 documents a
warm quick lint takes 38 s, and a full one 87 s; `luria index --verify` takes 61 s. Which runs when is the
workflow's choice; the lint action takes `quick: "true"`.

`lint.mute` is the other direction: a class named there is not reported at
all. Where `fail_on` changes what a finding *costs*, `mute` decides whether
it is heard — the blunter instrument, for a check a project has decided is
not useful to it, where an acknowledgement directive is the right shape when
the finding is about one document and carries its reason at the citing site.
Every failable class is mutable, plus `acknowledged-uniformity`, which is
mutable only: a project cannot promote its own acknowledgement to a failure.
Naming a class in both is refused rather than resolved — a record cannot
both enforce a check and refuse to hear it, and guessing which was meant
would make one of the two settings a lie. `luria reports` renders the full
accounting either way, so muting changes what a run prints and not what the
record says.

An extension may promote one of its own classes on a setting of its own,
without `fail_on` naming it, and the failure names that setting:
`luria-sources` fails `source-unchecked` under `network: require`.

## luria ack

```
luria ack [CODE] [--reason TEXT] [--scope line|file] [--until YYYY-MM-DD]
```

Writes an acknowledgement directive at every site the citation scan
reports unacknowledged for CODE: `unresolved-ok:` for a code that names
nothing on purpose. A citation a reported pattern lists is acknowledged by
hand, with `pattern-ok: <pattern> CODE — <reason>` in the citing file, and
`luria ack` says so rather than writing it. The code comes from the scan, never from a person — a
directive transcribed by hand is the one place an acknowledgement can be
silently wrong. With no code it prints what could be acknowledged and
writes nothing.

```console
$ luria ack
ADR-001 — cited but not in force, 1 unacknowledged site(s)
    docs/README.md:23

luria ack <CODE> --reason "..." writes the directive at each site above.
$ luria ack ADR-001 --reason "the decision this page replaced"
acknowledged ADR-001 at docs/README.md:23
wrote 1 directive(s)
```

`--scope` is `line` (one directive per citation, the default) or `file`
(one per file); `--until` gives the directive an expiry, after which every
check behaves as though it had never been written. The directive syntax
itself is in [comment directives](directives.md).

## luria reports

```
luria reports [--out DIR]
```

Writes the two status reports (default: the configured `reports` path,
`docs/reports/`): **pending-decisions** — every `Proposed`/`Deferred`
document with age and citation counts — and **reference-status** — codes
resolving to nothing, files opted
out of checking, and directives that no longer apply. `luria index` writes
these too; the standalone command exists for CI jobs that want only the
reports.

## luria collect

```
luria collect [DIR] [--commit] [--version V] [--at REF] [--date YYYY-MM-DD]
```

For each configured fragment directory (or just `DIR`): read every
fragment in the order it entered git history, insert the non-empty ones at
the target's `<!-- luria-insert-here -->` marker (the `changelog` style
adds a dated heading; the default appends), and delete the fragments.
`--commit` stages and commits the result with `[skip ci]` — the shape a
scheduled CI job wants.

In the `changelog` style every fragment's `### Breaking` section is lifted
into one `### Breaking` that opens the batch, newest first.

At a release:

- `--version V` heads the changelog batch `## V — <date>` and writes it
  even when only stubs were filed ("No user-facing changes."). A version
  the target already has a section for is not collected again.
- `--at REF` collects only the fragments the tree of the git ref `REF`
  holds (the release's tag), leaving what merged after it for the next
  batch.
- `--date` dates the batch, today by default.

## luria release-notes

```
luria release-notes VERSION [--link-base URL] [--body FILE]
```

Prints `VERSION`'s section of each `changelog`-style target, as `luria
collect --version` wrote it: breaking changes first. `--link-base` makes its
relative links absolute against the release's tree on the forge
(`https://github.com/OWNER/REPO/blob/TAG/`), so they work on a release page.
`--body FILE` prints that release body with the notes spliced in first,
between markers, replacing an earlier copy, so a re-run does not stack two.
A version with no section is refused, naming the collect command that
writes it.

## luria concretize

```
luria concretize [--check]
```

<!-- unresolved-ok-block: ADR-tmp3kf9x — an illustrative temporary code, not a citation -->
For schemes with `allocate = "merge"`: assign each temporary code
(`ADR-tmp3kf9x`) the next real number, rename the file, rewrite every
reference in docs and scanned code, and record the old spelling under
`formerly:` so stale spellings keep resolving. Run it where merges
serialize — the push-to-main CI job — and never on a PR branch, which
would re-create the collision the temporary codes exist to avoid.
`--check` exits non-zero while any temporary code is pending.

The rewrite also reaches `luria.yaml`, whose comments and blurbs cite
decisions too. It renders no view: a job that wants the views to show the
new codes runs `luria index` after it, as the generate action does with
`views: "true"`.

## luria unconcretize

```
luria unconcretize CODE [CODE ...] [--noformerly]
```

The inverse of `luria concretize`. Each named document is renamed to a
fresh temporary code and loses its `number:`. Every whole occurrence of its
code is rewritten to the temporary one, in the files `concretize` rewrites,
`luria.yaml` included. `LIT-156` is not matched inside `LIT-1563`, nor
`ADR-068` inside `LU-ADR-068`, and another document's `formerly:` block is
left alone.

The old code is recorded under the document's `formerly:`, as `concretize`
records a temporary one. A citation the rewrite cannot reach (a PR thread,
a commit message, another repository) then still finds the document once it
is numbered again. `--noformerly` records no alias. The next `concretize`
numbers the documents again, in commit order.

Two uses:

- **A collision.** A branch's numbered document collides with the trunk's
  when the trunk takes the same number first. Run this on the branch
  *before* merging the trunk, while every occurrence in the tree still
  means the branch's document, and pass `--noformerly`, since the old code
  is the trunk's. With the alias, [ADR-068](../record/decisions.d/ADR-068.md) would still resolve to the
  trunk's document, because a live document outranks an alias of its own
  code. But the branch's document would carry a history that is the
  trunk's.
- **Renumbering.** Give back a run of numbers and concretize. The default
  alias keeps the old numbers resolving where nothing else claims them.

## luria remotes

```
luria remotes [--refresh] [--check] [--pin [CODE]]
```

Prints every foreign code the record cites, per remote, with the URL each
resolves to and the evidence behind it (explicit template, discovered
filename, or bare convention). `--refresh` re-discovers each remote's
actual filenames via the GitHub API and writes `remotes.lock.json` —
committed, so CI and offline checkouts resolve identically. `--check`
HEAD-probes every cited URL and reports what a reader would find: broken,
absent from the remote, or unverifiable because the repository is not
readable anonymously.

`--pin` endorses remote *content*: it fetches each document, hashes it,
and stores the hash in the same lockfile. A remote document has no status
this project can read, but a change in its bytes is knowable — `--refresh`
re-observes every pinned document, and `luria lint` reports each one whose
content moved on since its endorsement (the `remote-drift` warning class,
promotable via `fail_on`). Review the change, then
`luria remotes --pin CODE` endorses it again.

Every pin has a registration — the thing that says it should exist, and
whose removal retires it. `pin = true` on a remote (or one of its
schemes) registers the whole code family: each cited reference is pinned
automatically, and the lint reports any the lockfile has not endorsed
yet. A `pin:` comment directive registers one arbitrary URL where it is
cited. An explicit `--pin CODE` registers one ad-hoc pin, whose lockfile
entry is its own registration. A bare `--pin` syncs the lockfile to the
registrations — endorsing what is newly registered, re-observing what
exists, dropping what nothing cites or flags — and it never re-endorses
drifted content: that always takes the explicit command, so a scheduled
sweep cannot quietly launder a drift finding.

`--resolve` is gone from core. Checking that an `arxiv:` or `doi:` names
the paper the document claims is the `luria-sources` extension's job now,
and its command is `luria-sources resolve`. The flag remains only to print
where its work went. See [extensions](#extensions).

What gets hashed is the construction's *stable bytes*, not the page a
reader lands on. A GitHub file construction qualifies on its own; any
other remote declares where its stable bytes live with a `pin_url`
template — arXiv's immutable e-print archive behind its abstract page, a
forge's own raw scheme — because a rendered page's markup churns under
identical content, and a hash of it would cry wolf. Without either, the
command says so rather than storing a hash that would drift on its own.
Under the hood these are two entries in one table: a code relates to a
set of *named URIs* (`read`, `bytes`, and any name a project declares in
`remotes.X.uris`), each a template over one vocabulary — see the
[configuration reference](configuration.md).

An arbitrary URL — a spec, a dataset card, a post the design leans on —
is pinned by flagging it where it is cited
(`<!-- pin: https://… — why it matters -->`, see
[comment directives](directives.md)) and running the same `--pin`.
Deleting the flag retires the pin.

## luria migrate

```
luria migrate SPEC [--dry-run] [--commit]
```

Executes a migration spec from `record/migrations.d/` (`SPEC` can be a
path, a filename, or a unique prefix like `0001`; `luria new migration`
scaffolds one). Three operations:

- `rename_scheme` — rename a prefix wholesale: files move (`git mv`),
  every reference and anchor in the repository is swept to the new
  spelling, config tables are renamed, and each moved document is stamped
  `formerly:` with its old code.
- `move_doc` — move one document into another scheme, where it gets a
  temporary code for the next concretize.
- `promote_vocabulary` — turn a vocabulary into a scheme: one document per
  value (its old spelling kept as `slug:`, from which the scheme derives an
  alias such as `AREA-runtime`), every field that drew from it becomes a
  grouped reference, and the documents' values become those aliases.
  What a reference cannot carry is refused rather than dropped
  ([how to](how-to/promote-vocabulary.md), [ADR-124](../record/decisions.d/ADR-124.md)).

`rename_scheme` and `move_doc` take `strategy: supersede` to copy instead of move,
leaving a tombstone (`status: Superseded`, `superseded_by: …`) at the
old code. `--dry-run`
prints the full plan. `--commit` commits the sweep and appends the commit
to `.git-blame-ignore-revs`, so blame reads through the rename. The spec
itself is never swept: its mapping is the durable memory of the old names.

## luria site

```
luria site [--out build/site]
```

Stages the record as a [Quartz](https://quartz.jzhao.xyz/) vault: every
publishable page at its repository path (so all relative links keep
working), every page titled (`CODE: title` for a scheme document), the
record's facts (status · version · issue · influenced by · the typed edges
in and out of it) written into the staged frontmatter as properties Quartz
renders, codes registered as aliases,
README as the landing page, links to unpublished files redirected to the
repository, and the theme/branding from `site` rendered into
Quartz config. The published site gets search, backlinks, and a local
graph per page. The `actions/site` composite action builds the staged
vault with a pinned Quartz for GitHub Pages — see [adopting](adopting.md).

## luria export

```
luria export [--out build/record.sqlite]
```

Writes the record as one SQLite file: a row per scheme document (code,
scheme, number, title, status, version, date, path, the whole frontmatter
as JSON, and the body), a row per field value with list fields exploded
into positioned rows, the typed edges (`superseded_by:`, `influenced_by:`,
every declared reference field), every citation the lint's scanner counts
— where it sits, whether it resolves, whether a directive excuses it — and
every journal entry with its tags. Rebuilt from scratch on each run, so a
row never outlives its source; refuses to overwrite a file it did not
write. It is a generated view for asking the record questions with
`sqlite3`, Datasette or pandas — never a source, and not committed
([ADR-116](../record/decisions.d/ADR-116.md)).

## luria upgrade

```
luria upgrade [NAME] [--dry-run] [--root DIR]
```

Writes what a new version of Luria requires into a record that predates it.
With no `NAME`, lists the upgrades that exist and what each is waiting on:

```console
$ luria upgrade
temporary — each is deleted once every record has run it:

  luria upgrade relation-registry
      declare each relation once under `relations:`, and each repeated
      field once under `fields:`, from the per-scheme declarations
      remove when: optional: per-scheme declarations still load, so this
      stays while a record wants to move and is not a version boundary.
```

- `relation-registry` — rewrites per-scheme reference declarations into
  the shared `relations:` and `fields:` tables, and writes nothing unless
  the result loads to the same declarations.

**An upgrade luria has deleted runs from the release that last shipped
it.** 3.0 deleted `yaml` (`luria.toml` to `luria.yaml`), `statuses`,
`explicit-relations` and `value-views`, and the `retired-citations`,
`retired-premises` and `declared-meanings` upgrades. A record that has not
run one installs luria's `2.2.x` branch (not a PyPI release: see
docs/how-to/declared-meanings.md), runs it there, and then moves to 3.0. The
changelog's version sections say what each release broke and what moves a
record across it.

A record still naming `active`, `also_citable` or `retires_on` on a scheme,
or calling `docs(..., in_force=...)` in a view, fails to load. One message
names every such key, with what to write instead.
[Moving a record onto declared status meanings](how-to/declared-meanings.md)
walks through both ways across.

`--dry-run` prints what would be written. `--root` points the run at a tree
that is not the working directory, for upgrading a record from outside it.

**Every command here is temporary by construction.** An upgrade exists to
move records that predate a change onto it; once they have moved it is dead
code that still has to be read, tested and explained. Each one carries the
condition for its own deletion, and `luria lint` reports an upgrade
luria's own record no longer needs as `spent-upgrades` — so the question of
removing it comes up on its own rather than waiting to be remembered. Only
the record that ships the upgrade code is told: deleting it is the remedy,
and no other record can take it. Nothing here goes
through the config loader: the config an upgrade repairs is the config the
new version refuses to load, so a command that needed it would be unrunnable
in exactly the situation it exists for.

## Extensions

Core luria answers from the record and the committed lockfile. A check that
has to ask a third party lives in its own package, and a record opts into it
by naming it under `extensions:` in `luria.yaml`. The mapping under the name
is that package's own settings:

```yaml
extensions:
  sources:
    network: auto
    titles:
      ARXIV:
        url: https://export.arxiv.org/api/query?id_list={1}.{2}
        pattern: <entry>.*?<title>(.*?)</title>
```

The name is an entry point in the `luria.extensions` group. An extension's
classes are reported like core's: `fail_on`, `baseline` and `mute` accept
them, and its stale directives join `stale-directives`. Installing a package
turns nothing on. A record that names an extension no installed package
provides fails the lint, because the check it asked for did not run.

The one extension so far is `luria-sources`, in
[`extensions/luria-sources`](../extensions/luria-sources/README.md). It
compares a document's arXiv or DOI title with what the metadata host
serves, and reports `source-mismatch` and `source-unchecked`. Its README has
the settings, `luria-sources resolve`, and the mapping from the luria 2.0
keys. luria refuses to load `lint.network` and a remote's `title_re`, and
names where each went. A leftover `uris.title` is left alone, since `uris` is
a table of any named URIs.

## Environment

- `LURIA_ROOT` — overrides project-root discovery; how CI and the test
  suite point a run at a tree that is not the working directory.
- `LURIA_JOBS` — caps the thread pool used for rendering, scanning, and
  URL probing. `LURIA_JOBS=1` is the deterministic escape hatch.

Every module is also runnable standalone (`python -m luria.ref_status
--all`) for projects that vendor a file rather than installing the
package.
