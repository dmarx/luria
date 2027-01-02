# Changelog

Assembled from `changelog.d/` fragments on a cadence — never hand-edited
([ADR-002](record/decisions.d/ADR-002.md)).

<!-- luria-insert-here -->

## 3.5.0 — 2027-01-02

### Breaking

- `luria lint` fails a scheme document whose `title:` cites a code, this
  project's or a remote's. Reword the title and its heading, or put the code in
  backticks if it is only mentioned; cite it in the body or a reference field.
  Journal titles are not checked ([ADR-190](record/decisions.d/ADR-190.md), [#393](https://github.com/dmarx/luria/issues/393)).

### Changed

- The workflows `luria init` writes run mantle's `main` and not a commit of
  it, so a record's site and published files follow mantle without an edit. To
  move a record made before this, change `dmarx/mantle@COMMIT` to
  `dmarx/mantle@main` in `pages.yml`, and `dmarx/mantle/publish@COMMIT` to
  `dmarx/mantle/publish@main` in `docs.yml` ([ADR-192](record/decisions.d/ADR-192.md)).

### Changed

- A `sibling` no longer joins two lines of a chain into one. A rival that is a
  step in another line stands alongside in both, and the lines stay separate.
  One on no line stands alongside in each it is compared with. A line's
  `invariant` no longer counts a rival from another line; the edge between them
  is still checked ([ADR-191](record/decisions.d/ADR-191.md), [#210](https://github.com/dmarx/luria/issues/210)). The chain page follows with mantle's own change.

### Fixed

- `luria ack` no longer disarms a directive already above the line it
  acknowledges. Acknowledging a second code on a line used to put the first
  directive out of reach, so its finding came back. The two now share a line,
  and in code, where a comment runs to the end of its line, the second code
  joins the first directive.

### Changed

- A field may be declared with only a `blurb` or `label`. The record
  description lists it as optional and says what it is for, and nothing checks
  it. It used to be refused unless it also carried a constraint ([#319](https://github.com/dmarx/luria/issues/319)).
- The template check no longer reports a list in an untyped field, which may
  hold any value.

### Fixed

- A command that edits `luria.yaml` or `views.yaml` keeps the file's own
  indentation. `luria upgrade` and `luria migrate` used to rewrite every line of
  a file indented any other way than luria's, burying the change in the diff. A
  file that mixes styles comes out in the one it uses most ([#523](https://github.com/dmarx/luria/issues/523)).

### Fixed

- A `luria.yaml` of the wrong shape is refused by name instead of crashing: a
  scheme with no `dir:`, a journal with no `output:`, an entry with nothing
  under it, or a table written as a list ([#330](https://github.com/dmarx/luria/issues/330)).
- A family or settings table with nothing under it, as when every entry is
  commented out, reads as an empty one instead of crashing. `remotes:` alone
  declares no remotes.

### Fixed

- `luria new` leaves out a derived field the template carries. Its value comes
  from another field, so every document filed from such a template started in
  violation ([#235](https://github.com/dmarx/luria/issues/235)).
- `luria init` no longer writes a workflow that cites one of luria's own
  decisions as if it were the new record's, which `luria ack` then listed
  as an unresolved code.

### Fixed

- `luria ack` writes a directive only where it is read as a comment. A citation
  in frontmatter gets a `#` comment above its field, where `<!-- -->` used to
  become part of the value or break the YAML ([#321](https://github.com/dmarx/luria/issues/321)). One inside a docstring or
  a fenced block is named and left alone, where `#` used to be written into
  the text and acknowledge nothing ([#320](https://github.com/dmarx/luria/issues/320)).
- `luria ack --scope file` keeps a shebang and a coding line first.

### Fixed

- The repair no longer links a code in the heading that copies `title:`, which
  made the two disagree and failed the next lint ([#393](https://github.com/dmarx/luria/issues/393)).

### Changed

- `luria new` accepts an issue number in a title, which it refused along with
  codes.

### Changed

- `luria init` scaffolds a `code` role that names `views.yaml`, and
  `luria upgrade check-bundles` writes one where the file exists. Its blurbs
  and comments cite the record, but no role read it, so a wrong code there went
  unreported and `luria concretize` left temporary codes in it. A record
  already on roles adds `views.yaml` to the `paths:` of a role with
  `checks: code` ([#510](https://github.com/dmarx/luria/issues/510)).

### Fixed

- `luria new` files `--title`, `--summary`, `--status` and `--body` exactly as
  typed. Fire read each as a Python literal, so `--title "One, two"` crashed
  for a scheme document and titled a journal entry `('One', 'two')`; now the
  shell's quotes are all it takes. `--tags` and declared fields still take a
  comma-separated list.
- A title holding both kinds of quote, or a backslash, is written as valid
  YAML; it used to be written with Python's escaping ([#522](https://github.com/dmarx/luria/issues/522)).

### Fixed

- A field's `default` is read by everything that reasons over the record's
  facts: reported patterns and their comparisons, `coverage:` rules, shared
  fields (`invariant`), and a record's own programs under `logic:`. A document
  that left the field out was missing from all of them, so a pattern such as
  `(c:CLAIM {retention: 'unreviewed'})` matched nothing when every document
  relied on the default ([#410](https://github.com/dmarx/luria/issues/410)).
  A record with such a field may see new pattern rows, or a coverage finding
  clear. `luria export`'s `fields` table still holds only what each document
  wrote.

## 3.4.1 — 2027-01-01

### Breaking

- A scheme that names no `allocate:` now allocates at merge: `luria new`
  prints a temporary code, and `luria concretize` numbers it on the default
  branch ([ADR-189](record/decisions.d/ADR-189.md)). To keep numbering at filing, set `allocate: filing` on the
  scheme. Documents already numbered are unaffected.
- `actions/generate` fails a default-branch run that finds a temporary code,
  also when `concretize` is not `"true"`. Pass `concretize: "true"`, as the
  scaffolded workflow does.

## 3.4.0 — 2026-12-31

### Added

- `luria mcp` serves luria's write operations to an agent over the Model
  Context Protocol (stdio), beside mantle's read-only record server. Its
  first two tools: `source_of(path, line)` names the views.yaml binding
  that writes a generated file and the passage, and the line of it, that a
  given line comes from (or says why it cannot); `edit_source(path, old,
  new)` replaces text once in a record document or luria.yaml, refused in
  luria's own words when luria would refuse the result. It never commits
  or pushes ([ADR-188](record/decisions.d/ADR-188.md)).

### Changed

- `lint.check_document` holds a document's own frontmatter checks, which
  `check_frontmatter` ran inline, so that an edit is checked by the same
  code before it is written.

### Added

- A record can name its own clingo programs under `logic:`: a `.lp` file
  in the repository, the fact families it reads, and the atoms it reports.
  Each reported atom is a warning class `<program>.<predicate>`, gated by
  `fail_on`, `baseline` and `mute`, and acknowledged by `pattern-ok:` in the
  document its first argument names. A program with `#script` or
  `#include` is refused at load. One that has other than one answer set is a
  lint violation naming it ([ADR-185](record/decisions.d/ADR-185.md)).
- `facts.INTERFACE` declares each fact family's predicates and arities, the
  interface a record's program reads. Changing it is a breaking change.

### Added

- Coverage rules: a top-level `coverage:` table declares that every value of
  a vocabulary (optionally only those whose source document is at a status)
  is named in a field by some document of a scheme (optionally at a status
  or status group). Each rule is a warning class named after it, gated by
  `fail_on`, `baseline` and `mute`, and acknowledged by `coverage-ok:` in the
  value's source document ([ADR-183](record/decisions.d/ADR-183.md)).

### Added

- `undescribed-fields`, a warning class beside `undescribed-schemes`: a plain
  field, a vocabulary, a relation or a vocabulary value that declares no
  `blurb`. Off by default; `lint.describe` names the kinds to check
  (`fields`, `relations`, `values`), and `lint.describe_ok` excuses one with
  its reason ([ADR-184](record/decisions.d/ADR-184.md)).

### Fixed

- The reference's list of warning classes named neither `derived-relations`
  nor `divergent-relations`; a test now holds it to the classes the lint has.

## 3.3.1 — 2026-12-29

### Changed

- A sourced vocabulary's term whose document has no `summary` is described by
  the first paragraph of the document's body, where it had no description
  ([ADR-156](record/decisions.d/ADR-156.md) v3).
- `promote_vocabulary` notes where a term came from in a comment when the value
  had no blurb, so the note isn't read as the term's description.

## 3.3.0 — 2026-12-28

### Fixed

- `luria repair` drops an entry from a relation list that has comments
  between its entries. It read the list only up to the first comment, so
  dropping the entries above one removed the field's header and orphaned
  those below: `repair` crashed on the frontmatter it had just broken, or,
  where the field above was also a list, would have merged them into it. An
  entry below a comment, or with a trailing one, was not dropped at all.
  Found moving the anthology of the SOTA onto luria 3.2.0, where 16
  documents explain an entry this way.

## 3.2.0 — 2026-12-28

### Breaking

- Which text checks read which files is the record's to say, not
  luria's ([ADR-182](record/decisions.d/ADR-182.md)): a top-level `checks:` table names bundles of
  checks, and a role's `checks:` binds bundles to its files. luria
  builds no file set in, so `code.globs` is refused when the config
  loads, and a record that binds no check is a lint violation. Run
  `luria upgrade check-bundles`: it writes the four file sets luria read
  until now as roles (`sources`, `code`, `workflows`, and `cited` on any
  role that named paths) and the bundles that reproduce what each got,
  then deletes `code.globs`, keeping its comments.

### Added

- `roles.X.sources: true` names the record's own sources, read from its
  schemes, journals and fragments. A role never includes a generated
  file.
- `luria lint --explain PATH` prints the roles that name a file, their
  bundles, and the checks they resolve to.
- `luria lint --checks NAME` (a bundle or a check) and `--role NAME`
  narrow what the text checks report, so CI can split them across jobs.
  The reference scan still reads the whole corpus, and the record checks
  run in every job.

### Changed

- `luria concretize` renumbers temporary codes in every file a role
  names. A workflow file the old `code.globs` missed, such as a
  `.yaml` one, is renumbered and scanned for citations now.

### Changed

- The configuration reference's stamp line, which luria exports for
  mantle to lay out, says the page is generated by `mantle publish`, not
  by `luria index`, which is retired ([ADR-181](record/decisions.d/ADR-181.md)). The rest of the page's
  stamps are mantle's (`dmarx/mantle#102`).
- The workflows and the init template pin mantle at the merge of
  `dmarx/mantle#102`, which stamps its default page text as
  `mantle publish`'s and pins luria 3.1.0.

## 3.1.0 — 2026-12-27

### Breaking

- `paths.docs` is retired ([ADR-180](record/decisions.d/ADR-180.md), item 4). luria writes no page, so
  the directory it wrote two of them into names nothing: each page is
  where its views.yaml binding puts it. The loader refuses the key and
  says so; `luria upgrade publication` binds a record description luria
  left there, then deletes the key. Needs mantle with the `docs-index`
  layout (`dmarx/mantle#101`): an older mantle's record meta reads the
  attributes this removes.

- `luria index` is retired ([ADR-181](record/decisions.d/ADR-181.md)). It rendered no page since luria
  stopped writing views, and `--check` could not fail. Run with any flags,
  it exits 2 and says what replaced it: delete the step. The generate
  action drops its `luria index`, `--check` and `--verify` steps and its
  `verify` input.
- `luria lint` fails on a fragment link that reaches only an `<a name=>`
  or nothing at all, the check `luria index --verify` ran. It reads
  sources, so it now runs wherever the lint does, a contributor's machine
  included.
- `luria lint` fails on a README region luria filled until 3.0
  (`<!-- luria:badges -->` and the like), which `luria index` only printed
  a line about. Keep the region's text as prose and delete its markers.

- luria writes no page. The page of a `render: document` scheme, the record
  description and, in luria's own tree, the configuration reference are
  written by mantle's publication, from `scheme-document`,
  `record-description` and `configuration-reference` bindings in
  `views.yaml` ([ADR-180](record/decisions.d/ADR-180.md)). A `render: document` scheme keeps its `render`
  and `output` keys, but the loader refuses it until a binding writes that
  `output`. `luria upgrade publication` writes the binding, and binds a
  record description luria wrote (stamped, at `<paths.docs>/record.md`)
  where it is; `luria init` binds both.
- `luria.views`, `luria.templating` and the `record.md.j2` template are
  gone, and with them the `jinja2` dependency.

- luria no longer reads `paths.docs` ([ADR-180](record/decisions.d/ADR-180.md)). Every page there is one
  luria or mantle writes, so the reference checks, the lint's citation
  counts, `luria link` and `repair` read the record's sources, the files at
  the root and `code.globs` instead. A hand-written page under `docs/` is no
  longer checked: file it in the record, as a DOC or a passage, or name it
  in `code.globs`. `luria upgrade docs-scan` lists the ones a record still
  has.
- The docs-index check is removed: `docs/README.md` no longer has to link
  every page under `docs/`.

### Changed

- The workflows and the init template pin mantle at the merge of
  `dmarx/mantle#101`, which adds the `docs-index` layout and reads a
  luria with no `paths.docs`.

### Changed

- `luria init` no longer scaffolds `docs/README.md` by hand. It binds
  mantle's `docs-index` layout there in `views.yaml`, which lists every
  page the other bindings write, so the list cannot drift from them. A
  `docs/README.md` the project already wrote stays its own and is left
  unbound.

### Removed

- `luria.ci` and `luria.view_checks`, and `adr_index`'s rendering and
  staleness functions. `adr_index` keeps the document reading the other
  commands share.

### Fixed

- CI and the init template's workflows pin mantle at a commit whose
  generated-files list names a scheme read as one page by its title. The
  previous pin printed "the [object Object] document" in CLAUDE.md.

### Changed

- CI and the init template's workflows pin mantle at a commit that writes
  the three pages.

### Changed

- The configuration reference's prose is filed in luria's record, as
  passages that name the section they describe in a `configuration:` field
  ([ADR-180](record/decisions.d/ADR-180.md)). Its codes are now linked and checked like any other record
  prose. `luria export` carries the reference's facts in luria's own tree
  (`descriptions`, row `configuration`): the schema's sections and rows with
  that prose joined to them, so the page can be laid out by mantle.

### Fixed

- The reference describes `lint.divergent_relations`, which had a section
  headed only by its class name.

### Added

- `luria export` writes a `descriptions` table: one row per page that
  describes the record rather than listing it, with the page's facts as
  JSON. Its `record` row holds what the record description is made of
  (each scheme's contract, the kinds `luria new` files, the settings off
  luria's defaults), so a generator laying the page out derives none of
  it again ([ADR-180](record/decisions.d/ADR-180.md), item 4).

### Fixed

- `repair` no longer edits a page mantle writes once per term
  (`output: …/{term}.md`). It pruned a directive that page carried from its
  source, mantle wrote it back, and each promotion made two commits.

## 3.0.0 — 2026-12-25

### Breaking

- `luria index` fills no README regions: the `luria:badges` count, the
  `luria:citation` BibTeX entry and (already) `luria:site`. The modules
  behind them (`luria.badges`, `luria.citation`, `luria.readme`) are
  removed. A README that still holds a marked region keeps its text, and
  each `luria index` names the region; delete its two markers, or make the
  README a document mantle writes ([ADR-179](record/decisions.d/ADR-179.md)).
- `luria index --check` no longer reads the README.

- `luria site` is removed, with `actions/site` and the Quartz vault they
  built. mantle's site action publishes the record instead. Its `luria`
  input is the luria to export the record with (`luria>=3` in the template).
- `site:` in `luria.yaml` is refused by name. `luria upgrade publication`
  deletes it and moves `site.title` to `views.yaml` `title`. It names what
  has no place in mantle's site: branding, `exclude`, `page_title` and
  `social_cards`.
- The lint findings that read `site:` are removed: `unlinked-site`, and the
  warning that `site.exclude` withheld pages a `cite: page` scheme's
  citations resolve to. A `fail_on`, `baseline` or `mute` naming
  `unlinked-site` must drop it.
- `luria index` fills no README `luria:site` region. A README that still
  has one is told so on each run.

- luria writes no status reports, and `luria reports` is gone ([ADR-171](record/decisions.d/ADR-171.md)).
  Pending decisions is now a mantle composition the record lays out: a
  passage, a `views.yaml` binding named `pending-decisions`, and SQL over
  mantle's `groups` and `citations` tables. `docs/how-to/publishing.md`
  gives the recipe. The reference-status and unbound-lineage reports are
  dropped, because `luria lint` already prints their rows, each with its
  sites. `paths.reports` is refused by name, and `luria upgrade publication`
  deletes it. The lint action's `reports-artifact` and `reports-path`
  inputs are removed.

- luria writes no page that mantle's publication can write ([ADR-171](record/decisions.d/ADR-171.md)): a
  scheme's index and its value pages, journal books, chain pages, pattern
  outlines and declared views. `luria.yaml` keys that asked for one are
  refused by name, each with the `views.yaml` binding that replaces it:
  - a scheme's `output` or `render: index`;
  - `views:`;
  - a journal's or chain's `output`;
  - a pattern's `output`.

  `luria upgrade publication` writes the bindings and deletes the keys
  ([how-to](../../docs/how-to/publishing.md#upgrade-a-2x-record)). Run mantle's
  `publish` action after `luria index` to write the pages.
- `luria views` is removed, and so are the status classes
  `retired-transclusions` and `view-drift`. A `lint.fail_on` naming either
  is a lint violation, as any unknown class is.
- `luria index --verify` checks only the views luria still writes: a
  hand-written file in the reports directory and a fragment link that
  reaches nothing. mantle's pages are mantle's to check.
- A record's site pages no longer list the views a document is "Rendered
  into".

- The `lint` action writes and uploads the status reports only when
  `reports-artifact` names an artifact, and names none by default: a
  disclosure is opted into ([DP-010](record/principles.d/DP-010.md)). On nucleation the reports were a
  minute of every lint, for an artifact nobody read. A workflow that wants
  them passes `reports-artifact: doc-reports`, the old default.

### Fixed

- `luria upgrade publication` deletes the status reports luria 2.x wrote (`reference-status.md`, `pending-decisions.md`, `unbound-lineage.md`), at `paths.reports` or, with no key, at the default `docs/reports/`. A report `views.yaml` binds is kept for mantle to overwrite. Before, a record that never set `paths.reports` kept its 2.x reports, and the lint scanned them as hand-written prose.
- `luria lint` reports a 2.x status report left on disk. The reports carried an italic stamp line, not the comment every other page luria wrote carried, so the check for pages luria no longer writes missed them.

### Fixed

- The site's build stamp names the luria that exported the record, not
  `0.1.dev1`. mantle's site action, pinned here, now fetches a shallow
  checkout's tags before installing luria from it.

### Documentation

- The README is a document of luria's own record ([DOC-031](record/docs.d/DOC-031.md)). Its "needs
  decision" badge is a mantle query.
- luria's site, as mantle builds it, opens on the docs map and keeps the
  docs apart from the record.

### Added

- A page stamped by `mantle publish` that no views.yaml binding writes any
  more is a violation, as a page stamped by `luria index` that luria no
  longer writes already is. For example, a document whose `path:` moved
  leaves its old page behind.
- A views.yaml `documents` binding counts as mantle's publication: luria
  reads each of its scheme's documents' `path:` (or the binding's `field`),
  treats those files as generated, and does not scan them.

### Documentation

- luria's documentation pages are documents of its own record:
  `record/docs.d/DOC-NNN.md`, written by mantle to the files under `docs/`
  that readers already use. Edit the DOC, not the page.

### Changed

- The README badge links the page `views.yaml` binds as
  `pending-decisions`, and shows the count alone when nothing is bound.

### Changed

- luria's CI and the `luria init` docs workflow pin mantle's `publish`
  action at `454c4768`. That mantle exports a pattern's `facet_by` values
  without a luria page for the pattern, so an outline that views.yaml binds
  keeps each row's facets on luria 3.0 (dmarx/mantle#87).

### Fixed

- `luria upgrade publication` keeps a comment written under a key it
  deletes. ruamel holds such a comment on the key above it, so deleting
  `render:` used to delete the note about the key that follows.
- The lint no longer reports a page of a per-term composition binding
  (`each: briefs`, output `docs/briefs/{term}.md`) as a page nobody writes.
  It already knew a value page's `{term}`; now it knows a term's.

### Changed

- luria's CI and the `luria init` docs workflow pin mantle's `publish`
  action to a commit on mantle's main (`83f4b5f8`). The old pin named a
  copy of the same change on a session branch, which would stop resolving
  once that branch is deleted. The code the action runs is identical.

### Added

- The lint reports a markdown file stamped as written by `luria index` that
  luria no longer writes and no binding names, so an upgrade leaves no
  orphan nobody regenerates.
- `luria init` writes `views.yaml`, binding the index of each scheme it
  scaffolds and the books of each journal, and its docs workflow runs
  mantle's `publish` action after `luria index`. `luria promote` binds the
  index of the scheme it creates.

### Changed

- `luria.views` is now a thin shim over the config, kept only so that the
  mantle luria pins can still read what luria writes.

### Fixed

- A file under a directory mantle's publication binds whole (a
  `journal-book` binding's `output`) is mantle's: `luria index` no longer
  writes, reports stale, or sweeps a journal book mantle writes. Before, a
  directory binding covered only its own path, so luria rendered the books
  beside mantle and would have swept the ones it did not render.

### Added

- `luria reports` says once per run that it is deprecated: a status report
  is to be a query view mantle lays out from `luria export` ([ADR-171](record/decisions.d/ADR-171.md)). It
  still writes the reports.

### Changed

- `luria repair` and `luria lint` read less, with the same output. On
  nucleation, warm, repair fell from 67s to 41s and lint from 164s to 90s
  (see the devlog entry for the measurements). Within one run, the corpus
  listings, its stat fingerprint, the parse of each document and each fact
  family are read once and shared until something is written. Repair asks
  git for a document's former alias only when the document changed since
  the commit, and skips a file with no temporary spelling when it upgrades
  legacy spellings.

## 2.5.1 — 2026-12-24

### Fixed

- The docs-index check now treats the directory of a file mantle publishes
  once per term (views.yaml `files:` with `each:` and `{term}` in its
  output) the way it treated a luria per-term view's directory. It no
  longer asks the docs index to link every page there.

## 2.5.0 — 2026-12-24

### Changed

- A chain's `output:` is optional. A chain without one is still walked and
  checked, but luria writes no page for it, and mantle's publication can
  write the page instead (views.yaml `files:` with `layout: chain`).
- A file that mantle's publication writes is treated as generated, like the
  view luria wrote in its place: the lint doesn't scan it, and
  `luria link --fix` doesn't rewrite it.

### Changed

- A file that mantle's publication binds (`views.yaml` `files:`) is left to
  mantle. `luria index` doesn't write it, `--check` doesn't report it stale,
  and it isn't swept from a view directory. A value page mantle writes is
  linked as a luria view's was. luria reads only where each binding's file
  lands, and a record without a `views.yaml` is unchanged.
- This record's decision index and its pages per tag and per status are
  written by mantle, and its `views:` are gone.

## 2.4.0 — 2026-12-24

### Breaking

- An edge is stated once ([ADR-174](record/decisions.d/ADR-174.md)). `luria link --fix` no longer writes a
  relation's converse into the other document, and a symmetric or
  undirected pair held on one side only is no longer a finding. Every
  reader gets the reverse by querying: luria's own checks through the
  relations solve, `luria export` as `WHERE target = ...`, mantle's site on
  the far document's page. A record that wants raw files to show both sides
  declares `complete: true` on the relation, and completion and the
  `one-sided-relations` finding then work as before. A directed pair with a
  `derived` side cannot be complete.
- The `undirected-relations` class is gone. A `fail_on`, `mute` or
  `baseline` that names it is reported as naming no class.

- `luria concretize` no longer runs `luria index` when it finishes, so it rewrites sources only. A job that relied on it to refresh the generated views must run `luria index` afterwards. luria's generate action already does this when `views: "true"`. The hidden render was why a record whose CI had stopped rendering views still had them rewritten every time a code was numbered.

### Added

- `duplicate-relations`: an edge stored on both documents of a relation
  stated once. `luria repair` drops the copy in the document whose code
  sorts later, so removing an edge takes one edit. On nucleation this finds
  753 second copies, and the edges every reader sees are unchanged after
  the repair.
- `luria export` indexes `edges.target`, so reading an edge backwards is a
  lookup.

### Changed

- mantle writes this repository's CLAUDE.md, not luria. The `bootloader`
  view and `record/views.d/CLAUDE.md.j2` are gone. CI's `docs-generate` job
  runs mantle's `publish` action (pinned to a mantle commit) after `luria
  index` and commits the file as the bot. `docs-check` lays it out on a
  pull request, so a passage tree that no longer composes fails there. The
  file's stamp now names `mantle publish` and its root passage.

### Changed

- This repository's CLAUDE.md is composed from passages. Its prose moved
  out of `record/views.d/CLAUDE.md.j2` into a new `SEC` scheme
  (`record/passages.d/`): `SEC-001` is the root, and its `parts:` give the
  sections in order. A passage that names a `query` (`generated-files`,
  `principles-in-force`) is followed by that derived list. The template
  now only lays the passages out. The generated-files list became a section
  of its own, and it names the Passages index too.
- A `views.yaml` at the root is this record's publication for mantle
  (mantle's publication decision): its `files.bootloader` composes CLAUDE.md from `SEC-001`,
  and mantle's `scripts/publish.mjs --parity` writes it identically below the
  stamp (dmarx/mantle#63). luria still writes the file.

### Changed

- `body` is reserved for a document's prose. A scheme declaring a `body` field or reference is refused, and a document writing `body:` in its frontmatter fails `luria lint`.

### Changed

- The upgrades 3.0 deleted run from luria's `2.2.x` branch, not from a
  PyPI release. The branch is 2.2.0 plus the `retired-citations` fix that
  keeps its own config write. PyPI's 2.2.2 was built from `main` and has
  none of these upgrades. The refusal message, `docs/cli.md` and the
  declared-meanings how-to give the install line:
  `pip install 'luria @ git+https://github.com/dmarx/luria@2.2.x'`.

## 2.2.2 — 2026-12-22

### Fixed

- `luria repair --prune_stale` drops a directive's first code together with
  the comma after it. It used to take the space before the code instead, so
  `pattern-ok: gate A, B` less `A` read `pattern-ok: gate, B`. The
  directive still worked, but it read as if the comma belonged to the name.
  Narrowing the anthology of the SOTA's check left 16 such directives.

### Fixed

- `luria upgrade relation-registry` puts every comment above the key it
  explained. ruamel files a comment under the key before it, so the upgrade
  deleted the comment above a key that follows a moved declaration (a
  scheme's `corrects`, say), and left a moved declaration's comment over
  whatever came after it. Now a comment on a moved field or relation goes
  above its entry under `fields:` or `relations:`, once even if schemes
  repeated it. A comment on a key that stayed stays above that key. A
  trailing `# comment` moves with its key. The upgrade reports a comment as
  lost only when its words appear nowhere in the result, and that report now
  counts trailing comments too.

## 2.3.0 — 2026-12-21

### Breaking

- `luria upgrade yaml`, `statuses`, `explicit-relations` and `value-views`
  are deleted; their sunset was 1.0.0. A record still on `luria.toml`, or
  predating declared statuses, explicit relations or value-page views,
  runs the upgrade with luria 2.2.0 first, then moves to 3.0. `luria
  upgrade NAME` for a deleted one says which release has it.

- `schemes.X.active`, `also_citable` and `retires_on`, and a view's
  `docs(..., in_force=...)`: a record naming one fails to load, with what
  to declare instead ([ADR-167](record/decisions.d/ADR-167.md), [#448](https://github.com/dmarx/luria/issues/448)). Run the upgrades
  with luria 2.2.0 first, then delete the keys, or declare each by hand:
  [Move a record onto declared status meanings](docs/how-to/declared-meanings.md)
  covers both.
- The built-in Proposed and Deferred: with `pending:` unset the pending
  report selects nothing, and says so. `luria upgrade declared-meanings`
  (2.2.0) declares them.
- `luria upgrade retired-citations`, `retired-premises` and
  `declared-meanings` are gone: run them with 2.2.0 before moving past it.

### Fixed

- A vocabulary sourced from a scheme (`source: TOPIC`) that declares no
  `label` or `blurb` takes the scheme's `title` and `blurb`, so the
  field's description and a value page's account of its set are no
  longer empty ([ADR-156](record/decisions.d/ADR-156.md)). `source:` alone is a whole entry; a record
  declaring both can drop the vocabulary's.

### Changed

- `promote_vocabulary` with `keep_values: true` moves the vocabulary's
  `label` and `blurb` to the new scheme and keeps only `alert` beside
  `source`, rather than describing the set twice.

### Fixed

- A config luria refuses is printed as its message, `luria: luria.yaml: …`,
  with exit status 2 and no Python traceback. Malformed YAML is reported
  the same way. A refusal is still a `ValueError` to code that catches one.
- The old status keys are refused in one message that names every
  occurrence, grouped by key, so a record fixes them all from one run. The
  how-to it points at is a URL, since `docs/how-to/…` is luria's path and
  not the record's.
- The spent-upgrade lint no longer reports `relation-registry`, which is
  optional and no version boundary. It had been reading the deleted
  statuses upgrade's plan for it.

### Documentation

- The examples' READMEs name `luria.yaml`, which each example has, in
  place of `luria.toml`.

### Added

- A published release collects the changelog under its version. `luria
  collect --version TAG --at TAG` writes a `## TAG — <date>` section from
  the fragments the tag's tree holds, even when only stubs were filed, and
  does not collect a version twice. `--date` dates it by the release
  ([ADR-169](record/decisions.d/ADR-169.md), [#464](https://github.com/dmarx/luria/issues/464)).
- `luria release-notes TAG` prints a version's changelog section with its
  links absolute against the tag's tree, and with `--body FILE` splices it
  into a release body above the forge's own list.
- The CI workflow, and the `docs.yml` that `luria init` scaffolds, run a
  `release-notes` job on a published release: collect, commit, and lead
  the release's notes with the section.

### Changed

- In the `changelog` style, every fragment's `### Breaking` section is
  lifted into one `### Breaking` that opens the batch. The fragment
  template has the heading and says what goes under it.

### Documentation

- `CHANGELOG.md` has sections for 2.1.0 and 2.2.0, with their breaking
  changes and the how-tos that move a record across them. The docs index
  has an "Upgrading luria" section.

### Added

- A pattern node's `WHERE` joins comparisons of its own fields with `AND`
  and `OR`, with `AND` binding tighter and parentheses to group:
  `(r:LIT WHERE r.status IN retired AND NOT r.status IN citable)`
  ([ADR-168](record/decisions.d/ADR-168.md)). A node, or one `OR` alternative of it, that can match no
  document is refused at load. `XOR` and `NOT (...)` over a condition are
  refused with the rewrite that says the same.
- [DP-020](record/principles.d/DP-020.md), "Complete the construct a case opens".

### Removed

- The `builtin-meanings` lint class.
- The `active`-word vocabulary check, and the record description's
  in-force column.

### Changed

- `luria upgrade explicit-relations` writes an old config's `active` and
  `retires_on` words as the successor reference's conditions and drops the
  keys.
- `luria promote`'s `active:` option is `status:`, the status the promoted
  documents get; `active:` is refused.
- The principles page states every principle's status.
- `luria new` starts a document with no template and no pending group at
  its vocabulary's first word.

## 2.2.0 — 2026-12-20

### Breaking

- The built-in `unbounded-acknowledgements` class is gone, and a `lint.fail_on`, `mute` or `baseline` entry naming it is a lint error. A record with `reliance:` fields runs `luria upgrade retired-premises` after `luria upgrade retired-citations`, as [the how-to](docs/how-to/declared-meanings.md) lays out ([ADR-167](record/decisions.d/ADR-167.md)).

- The built-in `retired-citations` class is gone, and an `inactive-ok:` directive excuses nothing. Run `luria upgrade retired-citations`, which declares the check as the record's own pattern and rewrites each `inactive-ok:` as `pattern-ok: retired-citations`. [Move a record onto declared status meanings](docs/how-to/declared-meanings.md) gives the order of the upgrades and what to check after each ([ADR-167](record/decisions.d/ADR-167.md)).

- `luria lint` no longer renders the views, so a template that does not render, a hand-written file in a view directory, and `view-drift` are reported by `luria index --verify` instead ([ADR-166](record/decisions.d/ADR-166.md)). The generate action runs it already; a workflow that runs `luria lint` alone adds `luria index --verify`.

### Added

- `luria upgrade declared-meanings` writes the status meanings luria still
  supplies as configuration the record owns: an `undecided` group per
  scheme with `pending: undecided`, a `required_when` on each successor
  field that states no status rule, and a named group for each view's
  `in_force=` call. Findings, reports and views read the same before and
  after ([ADR-167](record/decisions.d/ADR-167.md), [#448](https://github.com/dmarx/luria/issues/448)).
- The `builtin-meanings` lint class names each meaning a record still
  leans on luria for, until the old keys go.

### Changed

- `luria init` and the template declare `pending: undecided` and an
  `undecided` group, so a new record leans on no built-in meaning.
- `luria new` starts a document at the first word of its scheme's
  `pending` group when the record declares one.

### Documentation

- The declared-meanings how-to gains the step for this upgrade.

### Fixed

- A code whose prefix is longer than ten letters, such as `DISTINCTION-005`, is read as a code everywhere: in a directive's arguments, as a canonical spelling and an alias, as a remote's file and as a remote's default tail. The per-scheme pattern already found its citations, so it was cited and could not be acknowledged. Every generic reader now shares `config.PREFIX`, two letters or more, as `schemes:` sets no upper bound. On nucleation, 113 directive arguments that excused nothing now do: `luria upgrade retired-citations` reports 3,840 pairs instead of 4,013, and no argument it carries is left unread.

### Added

- A how-to, [Move a record onto declared status meanings](docs/how-to/declared-meanings.md): the two upgrades in order, what each writes, what to narrow afterwards, and what to prune, with nucleation's measured numbers as the worked example. [ADR-167](record/decisions.d/ADR-167.md).

### Fixed

- `luria upgrade retired-premises` refuses to run while `inactive-ok` directives remain, and says to run `luria upgrade retired-citations` first. Run first, it carried none of the dated acknowledgements, which were still `inactive-ok`. The citation upgrade would then have rewritten them for its own pattern only. On nucleation that order reported 50 rows instead of 36.

### Added

- A reported pattern can declare `acknowledgement: dated`. Only a `pattern-ok` with `until <date>` then answers for its matches. An undated one is reported stale, saying to give it a date, and `luria repair --prune_stale` leaves it alone. [ADR-167](record/decisions.d/ADR-167.md).
- `luria upgrade retired-premises` declares the reliance check luria used to build in. It writes a `retired` status group on each scheme a `reliance` field holds, and a `retired-premises` pattern declared `acknowledgement: dated` from the schemes holding those fields. It adds the pattern's name to each `pattern-ok` naming a premise its document depends on, and carries `unbounded-acknowledgements` entries in `lint.fail_on`, `mute` and `baseline` to the pattern. A `fail_on` becomes a baseline at the pattern's count when it has rows. On nucleation it reports 36 dependences that no dated acknowledgement answers for.

### Changed

- An alternation's fields are read per variant. A variant follows the fields its own scheme declares, and is refused only when it holds none of them. A hop that never lands is refused only when no variant from the same scheme lands on any of the far node's labels. One pattern can now span holders that declare different fields.

### Removed

- The built-in `unbounded-acknowledgements` class. It read "retired" from built-in status words and saw only undated acknowledgements, not the dependences themselves.

### Added

- `luria repair --prune_stale` removes `pattern-ok:` directives that answer for nothing: a directive that answers for no match is deleted, and a code no match holds is dropped from one that still answers. A directive naming no declared pattern is left, since the name may be a typo. The re-scan that guards the repair now also compares every reported pattern's matches. [ADR-167](record/decisions.d/ADR-167.md).

### Changed

- This record's own `retired-citations` check reports a citation of a `Superseded` or `Rejected` document only, and not from a file that also cites its successor. It no longer reports citations of `Proposed` or `Deferred` documents, which the pending-decisions report covers. The `pattern-ok` directives this left answering for nothing were pruned or rewritten.

### Fixed

- A code in a directive's reason is no longer read as a citation. The reference scan hides a directive through the end of its comment, as it already hid the name and arguments. A reason such as `— superseded by ADR-035` could satisfy a pattern's successor exception and make the acknowledgement look idle, or be reported as a citation the directive could not excuse. On nucleation this removes 67 such findings. A directive shown in prose, outside a comment, still hides only its head.

- `luria repair --prune_stale` said "removed [ADR-001](record/decisions.d/ADR-001.md) a directive" for a directive it deleted; it now says "removed a directive naming [ADR-001](record/decisions.d/ADR-001.md)".

### Changed

- The built-in `retired-citations` class leaves core ([ADR-167](record/decisions.d/ADR-167.md)). A citation of a document that is not in force is reported only by a pattern the record declares. `luria upgrade retired-citations` declares it for an existing record: a `scanned` role, a `citable` group on each scheme's status field, and a `report: true` pattern named `retired-citations`, so `lint.fail_on`, `mute` and `baseline` entries naming the class keep working. Each `inactive-ok:` becomes `pattern-ok: retired-citations CODE` with its scope, expiry and reason. The upgrade prints how many (file, code) pairs the old check reported, so the pattern's count can be compared with it. Phase 5 of [#448](https://github.com/dmarx/luria/issues/448).
- `luria init`'s template declares the same check, and `--schemes` adds each new scheme to it.
- `luria lint --quick` no longer reports retired citations: a reported pattern runs in the full lint only.
- An `inactive-ok:` directive excuses nothing now and is reported under `stale-directives`, with the upgrade named as the fix. `luria ack` writes `unresolved-ok:` only, and names the `pattern-ok:` to write for a cited code.
- The README's second badge, "cited, not in force", is removed; the pending report's "Unack." column and the reference-status report's retired section go with it.

### Added

- A role may be `scanned: true`: every file the reference scan reads, in place of a list of `paths`.

### Fixed

- A citation excused by `mention-ok:` is no longer a `cites` edge, so a pattern over citations does not match a code the text only names.

### Added

- `pattern-ok:` may name codes after the pattern name: `pattern-ok: inverted_premise CLAIM-001 — reason` answers only for the document's matches that hold CLAIM-001, as `inactive-ok: CLAIM-001` answers only for that code, so the next match at the same document is still a finding. A named code in no match is reported under `stale-directives`. Without codes the directive answers for every match at the document, as before. Phase 5 of [#448](https://github.com/dmarx/luria/issues/448) ([ADR-167](record/decisions.d/ADR-167.md)).

### Fixed

- A code named in a `pattern-ok:` directive is no longer read as a citation. A pattern over citations (`-[:CITES]->`) could otherwise match the directive's own mention of a code, and the acknowledgement would keep alive the match it answered for.

### Added

- A pattern node may name several labels with `|` between them, as Cypher writes label alternation: `(r:CLAIM|LEAD WHERE r.status IN retired)` matches a document of either scheme. It reads as one pattern per label, and every combination when several nodes alternate. Each variant is checked on its own, so a hop, property or group that one label cannot take is refused naming that label. A group named in a test resolves in each label's own scheme. A label named twice, or more than 256 combinations, is refused. A table page escapes the `|` in its column header. Inside a `WHERE NOT`, a node may go unlabelled, `(s)` or `()`, and stands on any document. Hops land on it, but none leaves it and it reads no field. This lets a successor exception be written across schemes: `WHERE NOT (w)-[:CITES]->(s)<-[:superseded_by]-(r)` leaves the successor's scheme to the field. A check that applies across schemes, such as a gate on citations of retired entries, can be one pattern instead of one per scheme. Toward phase 5 of [#448](https://github.com/dmarx/luria/issues/448) ([ADR-167](record/decisions.d/ADR-167.md)).

### Changed

- The statuses that retire a document are now read from the successor field's own `required_when` (for example `superseded_by: {required_when: {status: [Superseded]}}`), the rule a record already declares. They were read from the scheme's `retires_on`, a second copy that could disagree. `luria relate`, `luria migrate`'s supersede tombstone, `luria repair`'s successor recovery and the views' retired-transclusion check all read the same lookup, `statuses.retiring`. A scheme whose successor field lists several statuses now accepts each of them: `relate` no longer tells a `Replaced` lead to change its status when its field names `Replaced`. A supersede migration writes the first status listed. `retires_on` is the fallback where no such rule is declared, until the upgrade step writes one. On this record and on nucleation the retiring statuses are unchanged for every scheme. Phase 3 of [#448](https://github.com/dmarx/luria/issues/448) ([ADR-167](record/decisions.d/ADR-167.md)).

### Added

- `pending: <group>` declares which statuses the pending-decisions report selects. Each scheme that declares a group by that name on its `status` field is covered, in its own words: a lead list's `Open` and `Parked` work as readily as `Proposed` and `Deferred`. The report page lists each covered scheme's words and names the schemes it doesn't cover. A group no scheme declares is refused at load. Without `pending:`, a record keeps the built-in `Proposed` and `Deferred` until the upgrade step declares them. This record now declares `pending: undecided`, and its report selects the same 36 documents as before. Phase 3 of [#448](https://github.com/dmarx/luria/issues/448) ([ADR-167](record/decisions.d/ADR-167.md)).

### Changed

- This record's bootloader view lists the principles in an `in_force` group that DP's status field declares, through `docs('DP', group={'status': 'in_force'})`, instead of `in_force=true`, which reads the scheme's built-in `active` word. The output is unchanged. `in_force=` keeps working until the `active` key goes. This is the first consumer moved in phase 3 of [#448](https://github.com/dmarx/luria/issues/448) ([ADR-167](record/decisions.d/ADR-167.md)).

### Added

- `roles:` names the files that play a part by where they live. For example, `roles: {working: [".claude/briefs/**/*"]}` names the briefs. A role is a pattern label that stands on those files, and its files are scanned for citations even if the code globs miss them. `-[:CITES]->` is the hop from a document or a file to each document its text cites, taken from the same reference scan that `retired-citations` reads. Together they let a record write nucleation's working-documents gate, with the successor exception, as a reported pattern: `(w:working)-[:CITES]->(r:CLAIM {status: 'Superseded'}) WHERE NOT (w)-[:CITES]->(s:CLAIM)<-[:superseded_by]-(r)`. A match that starts at a file is reported at that file, and a `pattern-ok` there acknowledges it. A role node that reads a field or leaves by any hop other than `CITES` is refused, as is a `CITES` hop that lands on a role, or a reference field named `CITES`. `luria facts` prints the new `cites` and `role` facts. This is phase 2 of [#448](https://github.com/dmarx/luria/issues/448) ([ADR-167](record/decisions.d/ADR-167.md)).

### Added

- A pattern's membership test may name a group that the node's scheme declares on that field, in place of a list: `(c:CLAIM WHERE c.status IN retired)`, or `NOT ... IN pending`. Group names may contain hyphens. The group is resolved to its words at load, so the pattern doesn't repeat what the group already says. A group that isn't declared on that field is refused with the names of the groups that are, rather than matching nothing. A view's `docs()` takes the same reference, as `docs('CLAIM', group={'status': 'pending'})`. This is phase 1 of [#448](https://github.com/dmarx/luria/issues/448) ([ADR-167](record/decisions.d/ADR-167.md)).

### Changed

- The fact cache now also keeps two whole-record results between commands: every clingo solve, keyed by its program and facts, and the assembled reference scan, keyed by the content of every file it reads and the day ([ADR-162](record/decisions.d/ADR-162.md)). `luria lint` and `luria index --verify` no longer each redo them. On nucleation, after a one-file edit, the two take 126 s together instead of 148 s, with output identical to `LURIA_NO_CACHE=1`.

### Changed

- `luria lint` no longer renders the views ([ADR-166](record/decisions.d/ADR-166.md)). What only the rendering can show moved to the new `luria index --verify`. That covers a template that does not render, a hand-written file in a view directory, a fragment link that reaches nothing, and the `retired-transclusions` and `view-drift` classes, which keep the lint's `fail_on`, `mute` and `baseline`. The verify renders every view in memory and writes nothing. The generate action runs it by default (`verify: "true"`), on a branch and on the default branch, so the recommended workflow checks as much as before. A workflow that runs `luria lint` alone should add `luria index --verify`.

### Added

- `luria lint --quick` runs the checks that read one document at a time and the three lookup classes (`retired-citations`, `unresolved-codes`, `foreign-temp-codes`). It skips view rendering, the other status warnings and extensions. It is meant for every push; the full lint stays the default and gates the merge ([ADR-165](record/decisions.d/ADR-165.md)). Its verdict names what it did not check, so a quick pass never reads as a full one. The lint action takes `quick: "true"`. On nucleation a warm quick lint takes 38 s, against 116 s for the full one, and reports the same lookup findings.

### Changed

- A whole `luria lint` is one read pass, so each scheme is loaded once per lint instead of once per check, report and status section ([ADR-163](record/decisions.d/ADR-163.md)). The pass moved from the views into `luria/read_pass.py`, and `load_scheme` answers from it for every caller inside one; a write the process makes inside a pass is still seen. On nucleation a warm lint takes 116 s instead of 133 s, with byte-identical output.

## 2.1.0 — 2026-12-19

### Breaking

- luria refuses to load `lint.network` and a remote's `title_re`, and names their new homes: `extensions.sources.network`, and `extensions.sources.titles.<REMOTE>.pattern` beside `url`, which replaces `uris.title`. A record that used the identifier check installs `luria-sources` and moves the keys, as [its README](extensions/luria-sources/README.md) shows; one that did not deletes them ([ADR-164](record/decisions.d/ADR-164.md)).
- `luria remotes --resolve` is now `luria-sources resolve`. The old flag prints where it went.

### Changed

- Rendering the views does its shared work once per pass instead of once per page ([ADR-163](record/decisions.d/ADR-163.md)). Each scheme is loaded once, each template compiled once, and the record fingerprinted once; link bases are remembered per path; and a document's body is read only when a template asks for it. On nucleation the 94 view pages render in 22 s instead of 82 s, with byte-identical output. A whole `luria lint` takes 234 s instead of 306 s cold, and 136 s instead of 200 s warm.

### Changed

- The identifier check, which asks whether an `arxiv:` or `doi:` names the paper its document claims, is no longer part of core. It ships as `luria-sources` in `extensions/luria-sources`, and a record turns it on under `extensions.sources` in `luria.yaml` ([ADR-164](record/decisions.d/ADR-164.md)). Core lint no longer reaches the network.
  - The generate action's `resolve` input installs the extension from the action's own checkout (override with the new `sources-pip-spec` input) and runs `luria-sources resolve`.
  - `luria-sources` is not on PyPI yet; install it from `extensions/luria-sources`.

### Added

- `extensions:` in `luria.yaml`, for components a record opts into. Core loads each by entry point (group `luria.extensions`), and the classes it reports are reported, failed, baselined and muted like core's. A record that names an extension nobody installed fails the lint.

### Added

- What luria reads from each markdown file is kept between runs in `.luria/cache/`, keyed by the file's content, the config and luria's own source, so a run rescans only the files that changed ([ADR-162](record/decisions.d/ADR-162.md)). The cached facts are a file's directives, the references the link lint and fixer find, the citation scan's sites, the citations in a body, and the candidates for a split code. Whether a code resolves, which document a derived alias names, and whether a directive has expired are still worked out on every run. Output is the same with and without the cache. `LURIA_NO_CACHE=1` turns it off. `.luria/` writes its own `.gitignore`, so no record has to list it. The `generate` and `lint` actions restore the cache before running and save it after; `cache: "false"` turns that off.

## 2026-12-15

### Changed

- A value page is now a view page like any other ([ADR-160](record/decisions.d/ADR-160.md)). `luria views` lists each value page with its state, as `note-tags/ecology: docs/notes/tags/ecology.md (unpinned)`. A value page that lands where another view renders is refused, naming both. A template error names the page it broke on. Value pages carry the view stamp, which names their template.

**Breaking.** A value page (`<view>/<field>/<value>.md`) exists only because a view renders it. Declare one per field with `each: SCHEME.field`:

```yaml
views:
  note-tags:
    template: luria:scheme-value.md.j2   # or your own template
    each: NOTE.tags
    output: docs/notes/tags/{term}.md
```

Without such a view, `luria index` neither renders nor links a page per value, and deletes the pages it wrote before. `schemes.X.templates` is refused. To keep a record's pages as they were, run `luria upgrade value-views`: it declares a view for each grouped field and folds `templates.value` into it ([ADR-161](record/decisions.d/ADR-161.md)).

### Added

- A code a line wrap split at its hyphen, `CLAIM-` ending one line and `1081` opening the next, is reported by `luria lint` as `split-codes` and rejoined by `luria repair` before the link fixer runs, so it is linked in the same pass ([ADR-159](record/decisions.d/ADR-159.md)). Python's `textwrap` writes one whenever `break_on_hyphens` is left on, and no other scan reads it as a code. It is rejoined only when the joined code names a document or a former spelling of one. `CLAIM- 1081` on one line is rejoined in frontmatter, where a YAML dumper writes it back from a wrapped folded scalar, and left in the body, where it is a quotation of the defect.

## 2026-12-07

Value pages (`<view>/<field>/<value>.md`) are rendered from a shipped template, `luria:scheme-value.md.j2`, with output byte-identical to before. A scheme may replace that template with its own through `templates: {value: path}`, which gives the page the full view environment (`doc`, `inbound`, `outbound`, and the rest). A document's site page no longer lists every inbound edge through a field the citing scheme groups by. It shows one count per citing scheme instead, linked to that value's page. The new example `examples/topic-hierarchy` shows a topic template that collapses long member lists and subtopic lists by count.

### Added

- A vocabulary can read its terms from a scheme's documents: `vocabularies.<name>.source: TOPIC`, or `{scheme: TOPIC, key: slug, label: title, blurb: summary}` to name the fields read. Entries keep tagging by bare slug; each document is one term, a document under a temporary code included, and every reader of the vocabulary (closed fields, `each:`, `axis`, templates) sees the terms as before, each with its `code`. A document without the key, or two spelling one key, is refused at load ([ADR-156](record/decisions.d/ADR-156.md)).
- `promote_vocabulary` takes `keep_values: true`: it files one document per term and points the vocabulary at them, rewriting no entry, field or view.

### Added

- A field drawing from a sourced vocabulary is a typed relation to the documents its values spell ([ADR-158](record/decisions.d/ADR-158.md)). `tags: [endosymbiosis]` is an edge `tags` to the TOPIC whose slug it is, in the graph, the logic core's facts and the config's pattern checks, so a pattern can hop over it: `(c:CLAIM)-[:tags]->(t:TOPIC)-[:broader*]->(p:TOPIC)` reaches every ancestor of a claim's tags while the claim carries only its own. The value on disk stays a slug; a value no document spells is no edge.

### Fixed

- `promote_vocabulary` sees a field declared once under the top-level `fields:` and taken with `use:`. It read only each scheme's own `fields:`, so on a config using the registry it filed the documents, removed the vocabulary, and left every entry using a shared field holding values nothing declared. A shared field now becomes a registered relation, declared once as it was, and each scheme's narrowing of it rides along as a narrowing of the relation; a scheme that redefines the field rather than narrowing it is refused. Registered relations take `group`, which a promoted field needs. Found on Nucleation, where the planner saw 1 of the 9 fields drawing from `lines`.
- `promote_vocabulary` refuses a vocabulary a view iterates with `each:`, before writing anything. It used to write the config and then fail to load it, leaving the record half-migrated.

### Changed

- CI started by hand (`workflow_dispatch`) takes two inputs ([ADR-155](record/decisions.d/ADR-155.md)):
  `docs`, on by default, regenerates and lints the default branch as a push
  does, and `collect`, off by default, runs the changelog collection. The
  docs workflow `luria init` scaffolds has the same shape. A manual run
  started without inputs no longer collects.

## 2026-12-07

### Added

- `luria lint` fails a document whose `formerly:` list names its own code. A past address can never be the present one, and the way a list comes to do so is a rewrite of temporary codes to concrete ones that reaches the `formerly:` block, losing the old address with no other sign. Upstreamed from Nucleation, where a back-merge after a promotion had left 56 entries listing themselves.

### Added

- A template can ask what lands on a document and what rests on it
  ([ADR-151](record/decisions.d/ADR-151.md)): `inbound(doc, *fields)` and `outbound(doc, *fields)` give
  every relation into or out of a document, and `dependents(doc)` gives the
  reliance closure's count.

### Fixed

- A template reads a relation from either side, as chains, patterns and the
  lint do (`held/4`). A reference attribute such as `d.rests_on` now
  includes what another document states in the converse, after what the
  file itself states.

### Changed

- A view asks for the relations, the reliance closure, each document and
  each source line once per render. A 2,800-line page in nucleation went
  from 51 s to 3.9 s.

### Added

- A view may render once per term of a vocabulary ([ADR-150](record/decisions.d/ADR-150.md)). With
  `each: VOCABULARY` and `{term}` in the output's file name, one template
  renders one page per term, and reads the term as `term` (`value`, `label`,
  `blurb`). Each page is a view named `NAME/VALUE`, pinned and reported by
  that name. A page whose term is gone is an orphan, which `luria index`
  removes.

### Changed

- A `divergent-relations` acknowledgement can name the converses it
  accepts: `{converses: [grounds, rests_on], why: ...}`, with `null` for
  "no converse" ([#423](https://github.com/dmarx/luria/issues/423)).
  - A converse outside the list is still reported.
  - So is a difference of direction, explanation or invariant among the
    declarations that share an accepted converse.
  - An accepted converse that no declaration names any more is reported.
  - The reason-only form, which excuses the whole field, still works.
    Prefer the scoped form: the reason-only form also hid drift added
    after it was written.

### Fixed

- A reference that may name a remote's codes and declares a converse no
  longer crashes `luria repair` and the citation scan with `KeyError`. The
  remote has no far side to hold the converse, so `relations.pairs()` now
  yields pairs only for local targets. `superseded_by: {scheme: [LIT,
  ANTH], converse: supersedes}` was valid config that failed at the first
  document scan.

### Added

- **A relation registry** ([ADR-153](record/decisions.d/ADR-153.md), [#423](https://github.com/dmarx/luria/issues/423)). A top-level `relations:`
  table declares a relation once: its `field`, `converse`, which side is
  `derived`, and `between`, each source scheme mapped to its targets.
  Luria writes the forward declaration on every source and the converse
  on every target. A scheme can still declare a registered field to
  narrow it (`required`, `required_when`, `forbidden_when`, `label`,
  `blurb`). Declaring it as anything else is refused at load.
- **Shared fields.** A top-level `fields:` table declares a field table
  once, and a scheme takes it with `use: [name]`. The scheme's own table
  for that field, if any, is laid over the shared one.
- **`luria upgrade relation-registry`** rewrites a per-scheme config to
  use both tables:
  - it keeps comments, and prints any it could not keep;
  - it reports each field it left per scheme, and why;
  - it writes only if the result loads to the same declarations as
    before.

  On Nucleation's config it cut 3,209 lines to 2,268.

A config without these tables loads as before.

### Added

- A plain field can declare `type: integer`, with an optional `default`,
  `min` and `max` ([ADR-152](record/decisions.d/ADR-152.md)). The lint checks that the value is a whole
  number within the bounds, and refuses a boolean, a fraction or a list.
  An absent field is read as its default by the checks, the record page and
  the views, as a vocabulary's default is, so a template can sort on the
  field without guessing what an unwritten value means. A malformed
  declaration is refused when the config loads: a `default`, `min` or `max`
  without a type, a bound that is not a whole number, `min` above `max`, a
  default outside the range, `required` with a default, and `many`.

### Fixed

- The docs index check no longer asks for an entry per page of a view
  rendered per term ([ADR-150](record/decisions.d/ADR-150.md)). The pages' directory is the generator's, as a
  tag directory is, so `luria lint` exempts it as it exempts other generated
  view directories. Before, a project adopting `each:` passed its branch
  lint, where views are not generated, and failed on its default branch,
  with one "missing index entry" per page.

### Added

- An opt-in lint class, `divergent-relations` ([#423](https://github.com/dmarx/luria/issues/423)). It reports a
  reference field declared on several schemes that names a different
  converse, direction, explanation or invariant on some of them. Different
  targets and cardinality are not reported: a relation can point at
  different schemes and stay the same relation.
  - `lint.divergent_relations: true` turns it on.
  - A mapping of field name to reason turns it on and acknowledges those
    fields. An acknowledgement whose field no longer differs is reported.
  - Off by default. Each check is per-scheme, so luria had no way to see
    that copies of one relation had drifted apart.

### Added

- `also_citable:` on a scheme ([ADR-154](record/decisions.d/ADR-154.md)) lists statuses besides `active`
  that a citation may lean on: settled, but not replaced, such as an
  answered question, a finished lead or a skimmed reading. A citation of
  such a document is no longer reported as a citation of a retired one, and
  needs no `inactive-ok`. `luria ack` refuses to write one, and an existing
  one is reported stale and trimmed by `luria repair`. `active` keeps its
  meaning everywhere else. Listing the `active` word, the `retires_on` word,
  or a word the status vocabulary lacks is refused at load.

## 2026-11-30

### Added

- `site.social_cards` (default `true`): set it `false` to drop Quartz's
  per-page social-card images. Each page's preview then uses one site-wide
  image. On luria's own site the cards were 54 s of a 74 s Quartz build, and
  540 of its 1,642 files, so luria's record turns them off.

### Changed

- luria's Pages workflow deploys only from `main`. A run dispatched from
  another branch, for instance to time a site change before it merges, builds
  and uploads its `site-perf` report without publishing.

### Added

- The published site titles a page by `site.page_title`, a template over
  `{code}` and `{title}` ([#405](https://github.com/dmarx/luria/issues/405)). The default, `{code}: {title}`, is today's
  form; `"{title}"` titles pages by their title alone. A body heading that
  repeats the page title, with or without the code, is dropped either way.
  The template is checked by the same rule as a scheme's `heading:`.

### Added

- A scheme can set how its documents write their H1, with `heading:`, a
  template over `{code}` and `{title}` ([#405](https://github.com/dmarx/luria/issues/405)). The default, `{code}: {title}`,
  is today's form. `luria new` derives the H1 from it once the title is final,
  and finds the H1 in either form when replacing a body; `heading: "{title}"`
  scaffolds `# Title`. A template that does not place `{title}`, or names
  anything else, is refused at load. Decided in [ADR-144](record/decisions.d/ADR-144.md).

### Added

- `actions/site` takes a `timings` input. On, it runs `luria site` with
  `LURIA_TIMINGS=1`, runs `quartz build --verbose` with every line stamped by
  the new `luria.site_perf`, and uploads a `site-perf` artifact — step
  durations, Quartz's phase totals, a per-emitter timeline, the slowest
  markdown files, and the built output's files and bytes by kind (per-page
  social cards counted apart, `contentIndex.json` named) — also written to the
  job summary. Off by default.
- luria's own Pages workflow, and the template's, run that timed build weekly
  (Wednesdays 04:23 UTC) and on demand via the `timings` dispatch input, so the
  cost of publishing is a series rather than an anecdote.

### Documentation

- Three proposed decisions for replacing the Quartz publisher, with
  requirements drawn from CI history: a bespoke shell that renders the record
  in the browser ([ADR-148](record/decisions.d/ADR-148.md)), a LadybugDB export ([ADR-146](record/decisions.d/ADR-146.md)), and views
  computed in the browser instead of committed as markdown ([ADR-149](record/decisions.d/ADR-149.md)).
- Two more proposed decisions and a principle for the publishing overhaul:
  every generated view becomes a template luria ships ([ADR-147](record/decisions.d/ADR-147.md)); a
  journal may be consumed into its period books on the project's schedule,
  holding back entries a review hasn't read ([ADR-145](record/decisions.d/ADR-145.md)); and
  configuration says what the record is while CI says when the work runs
  ([DP-019](record/principles.d/DP-019.md)).

### Changed

- A journal's books are rendered from a template luria ships,
  `luria:journal-book.md.j2` (with its section and heading markup in
  `luria:journal-book-parts.md.j2`), instead of markup in Python. This is
  the first step of [ADR-147](record/decisions.d/ADR-147.md). The output is byte-identical to before on
  luria's, nucleation's, strata-g's and mantle's journals.
- luria's own templates are compiled once per process (`views.shipped`).

### Changed

- A document's H1 may be the title alone, `# Title`, as well as
  `# CODE: Title` ([#405](https://github.com/dmarx/luria/issues/405)). The lint's title check, the index's title fallback,
  the assembled principles document and the site's duplicate-heading drop all
  accept both forms. Only a document's own code is stripped, so a title that
  starts like a code (`# GPT-4: …`) is compared whole.

### Fixed

- Four decisions ([ADR-053](record/decisions.d/ADR-053.md), [ADR-082](record/decisions.d/ADR-082.md), [ADR-083](record/decisions.d/ADR-083.md), [ADR-086](record/decisions.d/ADR-086.md)) kept the scaffold's
  `# ADR-NNN:` placeholder in their heading. The old check stripped any
  code-shaped prefix and passed them; stripping only the document's own code
  found them, and the headings now carry their codes.
- The encoding tests passed their subprocess a scratch HOME, which hid the
  user site-packages. Where dependencies were installed there, `luria init`
  failed on `import jinja2` and the test reported an encoding crash. The
  subprocess now inherits the parent's import path.

## 2026-11-23

### Changed

- `luria new` refuses a `--title` that cites a code, which the repair would
  link in the heading and not in `title:`, so the lint would fail after the
  first repair ([ADR-143](record/decisions.d/ADR-143.md)). A code in backticks is a mention and passes.

### Added

- [ADR-142](record/decisions.d/ADR-142.md): a hands-free regime for an assistant working on a record,
  documented as an opt-in working agreement for projects with an
  integration branch; the template's `CLAUDE.md` carries it commented out.
  Upstreamed from Nucleation.

## 2026-11-09

### Added

- `luria unconcretize CODE [CODE ...]` gives each named document its number back as a fresh temporary code, drops its `number:`, and rewrites every whole occurrence of the code, its lower-case anchor spelling included, wherever `concretize` would. Run it on a branch whose number the trunk took first, before merging the trunk. It also renumbers a run of documents. No `formerly:` is recorded ([ADR-140](record/decisions.d/ADR-140.md)).

### Fixed

- `luria concretize` now rewrites `luria.yaml` too. A temporary code cited in a config comment or blurb used to survive concretization.

### Changed

- `luria unconcretize` now records the given-back code under the document's `formerly:` by default, so a citation the rewrite cannot reach still finds the document once it is numbered again. `--noformerly` records none, which is the choice for a branch whose number the trunk took. The rewrite also leaves other documents' `formerly:` blocks alone ([ADR-141](record/decisions.d/ADR-141.md), superseding [ADR-140](record/decisions.d/ADR-140.md)).

### Added

- An `undescribed-schemes` lint class names each scheme that declares neither `title` nor `blurb`, so that `docs/record.md` cannot say what its family is for. It is warn-first like every class, so `lint.mute` silences it and `lint.fail_on` makes it a gate. The default ADR scheme, the scaffolded ADR and DP schemes, and luria's own schemes now describe themselves, so a fresh `luria init` still prints no findings.

### Fixed

- `docs/record.md` leaves out a section that has nothing to show, heading and all. "What each family is" used to render its heading and introduction over nothing when no scheme described itself. That something is missing is reported by the lint, not written into the document.

### Changed

- `docs/record.md` is rendered from a template luria ships, `luria:record.md.j2`, in the sandbox views use ([ADR-139](record/decisions.d/ADR-139.md)). Its prose and layout are in the template, and `record_doc.context` supplies only facts from the config. The output is unchanged: it was byte-identical on luria's record, nucleation's, a fresh init and three fixtures.

### Added

- `luria repair --prune_stale` removes the codes in `inactive-ok`,
  `unresolved-ok` and `mention-ok` directives that answer for no site, and
  deletes a directive left naming nothing. That includes the directives the
  default repair leaves because their citation may have moved. It re-scans
  after writing and restores every file if any finding changed. Opt-in; the
  default repair is unchanged ([ADR-138](record/decisions.d/ADR-138.md), [#385](https://github.com/dmarx/luria/issues/385)).
- A `repair:` table in `luria.yaml` sets the standing value of every `luria
  repair` flag, so the CI repair uses it without the workflow passing it.
  All off by default; the command line overrides a key for one run. An
  unknown key or a non-boolean value is refused when the config loads.

## 2026-11-02

### Added

- **`luria repair` removes, from an `inactive-ok`, a code whose document is
  now in force** ([ADR-134](record/decisions.d/ADR-134.md)). It keeps the reason and the other codes, and
  deletes the directive only when it names nothing else. It never touches
  `unresolved-ok`, `mention-ok`, `target-ok` or `url-ok`, or a retired code
  that nothing cites any more.

### Changed

- `stale-directives` now reports an Active code in an `inactive-ok` even when
  the directive's other codes still excuse something, and names
  `luria repair` as the fix.

<!-- inactive-ok-file: ADR-084 — the decision this change supersedes -->

### Added

- **A converse pair can mark its derived side** with `derived: true` on that
  side's reference ([ADR-137](record/decisions.d/ADR-137.md)). Only the primary side is stored, and every
  reader gets the derived side from the converse, as `relations.edges()`
  already did. `luria repair` moves an entry written on the derived side to
  the primary side of the other document, or drops it where that side
  already holds it. CI therefore applies it on every pull request. A move
  that would make a relation run both ways, break a document's contract, or
  name no document is left as filed and reported. A pair marking both sides,
  `derived` on a field with no `converse`, and `derived` on a self-converse
  relation are refused when the configuration loads.
- **Lint class `derived-relations`**: an entry filed on a derived side, naming
  `luria repair` as the remedy, or saying why repair leaves it.
- **Lint class `undirected-relations`**: a converse pair that marks neither
  side, once per pair. Such a pair keeps working as before.

### Changed

- **`one-sided-relations` covers only symmetric relations and pairs that
  declare no direction.** A directed pair is never one-sided, because its
  derived side is computed. These two kinds keep [ADR-084](record/decisions.d/ADR-084.md)'s completion in
  `luria link --fix`. [ADR-084](record/decisions.d/ADR-084.md) is superseded for directed pairs.
- **`luria relate` says where the other side of a relation lives**: derived
  and never stored, moved by `luria repair`, or completed by
  `luria link --fix`. It used to claim `luria repair` wrote the converse,
  which it never did.

### Documentation

- **[ADR-136](record/decisions.d/ADR-136.md) states what belongs in `luria repair` and what in
  `luria link --fix`.** A write whose answer is a function of the committed
  sources goes in `repair`. Only a write that reads the author's change
  against HEAD stays in `link --fix` alone.

### Added

- A path pattern's node may test one of its own fields inside the node, in Cypher's inline node predicate. The forms are `(p:CLAIM WHERE p.status <> 'Active')`, `(o:CLAIM WHERE o.status IN ['Proposed', 'Active'])` and `(n:NOTE WHERE NOT n.status IN ['Read', 'Skimmed'])`. A test works inside `WHERE NOT` too, so a reported pattern can now say "no premise that is not Active". A document without the field matches no comparison. A comparison on another node, `AND`/`OR`, `=` (use the property map) and other operators are refused at load, by name. [ADR-135](record/decisions.d/ADR-135.md); [ADR-129](record/decisions.d/ADR-129.md)'s subset is amended to match.

### Added

- **A path pattern can render a page of its matches** ([#373](https://github.com/dmarx/luria/issues/373)). Give it an
  `output:`, and optionally a `title:`, and `luria index` writes one row per
  match there, one column per named node, including patterns no chain can
  walk. The page is a view luria supplies and a list, never a lint finding;
  `report: true` still makes a lint class, and a pattern may have both.
- `examples/argument-map` lists its unfinished steps on such a page.

### Changed

- Two renderers writing one path are refused at load, naming both.
- A view's `match` lists matches differing only in an anonymous node once.

### Added

- **Patterns can share a page.** Patterns naming the same `output:` render
  one outline of all their matches, merged by position. A claim, its
  arguments and their undercutters can be drawn at fixed depth from two
  patterns, `(c)<-[:concludes]-(g)` and `(c)<-[:concludes]-(g)<-[:undercuts]-(u)`,
  and an argument nothing undercuts is still listed.
- `facet_by` on a pattern with a page, as on a chain (default `[status]`).
- `layout: table` keeps the flat table, one row per match.

### Changed

- **A pattern page is an outline by default.** Matches nest by shared
  prefix, and each node is written as a chain step,
  `- [CODE](link) — title *(facets)*`, by the same renderer chain pages use.
  Chain pages are unchanged.
- `examples/argument-map` outlines its unfinished steps and adds a page of
  steps and the objections to them.

### Fixed

- **`luria lint` no longer stalls on a long author list.** The reference-entry
  detector's author-lead pattern backtracked exponentially on an entry with
  more names than it allows. One 26-author entry in dmarx/nucleation took four
  minutes, holding the interpreter lock, so every other thread stalled with
  it. The run of names is now possessive and fails in linear time.

### Changed

- **`luria lint` is about four times faster on a large record**, with
  byte-identical output: dmarx/nucleation (5,519 scanned files, network off)
  went from 614s to 145s on one machine. Besides the fix above: the reference
  scanners skip a scheme's or remote's patterns when its prefix is absent
  from the text, build their masks and line indexes with slices and `bisect`
  instead of a loop per character, and match the reference report's codes
  over a whole file rather than line by line. `is_generated`,
  `is_historical` and `link_base` index the config once instead of comparing
  paths on every call. A scheme's set of resolvable codes is kept until its
  directory changes. The lint's reference report reuses the corpus scan the
  report render already made, as `reports.reference_status` already did.

### Fixed

- The generate action's pull-request shape no longer lints a newer push's unrepaired commits. The action rebases its repair commit onto the branch before pushing, so a run that a newer push overtook pulled that push's commits into its tree, and the lint in the same job read their bare codes and failed. That run's red was stale, since the newer run repairs them, but it read as a failure. The action now repairs again when the rebase brought in commits, and pushes that repair with its own.

### Changed

- The template workflow `luria init` scaffolds, and this repository's own CI, cancel a pull request's run when a newer push overtakes it. The newer run repeats the older run's work, so the older run was wasted, and before the fix above it also went red. Runs outside a pull request each get a concurrency group of their own, so nothing on the default branch is cancelled or queued.

### Added

- A pattern declared `report: true` is a warning class named after the pattern. Each match is a row naming its first node's document; `lint.fail_on`, `lint.baseline` and `lint.mute` take the class like a built-in one, and a `pattern-ok: <name>` directive in that document acknowledges its rows. A reported pattern may not take a built-in class's name. [ADR-131](record/decisions.d/ADR-131.md).
- A top-level `reliance:` list names the reference fields that carry dependence. When set, the pending-documents table (console, `luria reports` and the committed report) gains a column of each undecided document's transitive dependents and ranks by it, age breaking ties. Unset, the report is unchanged.
- `load_bearing: N` adds the `load-bearing` warning class: every undecided document with at least N transitive dependents.
- `unbounded-acknowledgements`, with `reliance` set: an `inactive-ok` directive that excuses a retired document its own document depends on through a reliance field, and carries no `until <date>`.

### Documentation

- `docs/directives.md` lists `pattern-ok:`. The configuration reference describes `report`, `reliance` and `load_bearing`, and quotes a `match:` that holds a property map, since `: ` is not allowed in a plain YAML scalar.

## 2026-10-19

### Added

- `views`: a Jinja template rendered over the record into any file in the
  repository, a root `CLAUDE.md` included ([ADR-130](record/decisions.d/ADR-130.md)). `luria index`
  renders each view with the others, and `--check` reports a stale one.
  A template reads the record through `doc(code)`, `docs(scheme, **where)`,
  `vocabulary(name)`, `schemes()` and `journals()`. A document's
  attributes are its scheme's fields, read as the scheme's contract reads
  them: any frontmatter field, a vocabulary default, a reference as the
  documents it names. A document also has `code`, `body` and
  `part(heading)`. `docs(scheme, in_force=True)` keeps the documents whose
  status is the scheme's own `active` word.
  Templates write codes bare: the output is linked by the same fixer
  `luria link --fix` uses, in the output's own frame, and transcluded
  text is rebased from its source's frame. Templates compose with Jinja's
  `include`, `import` and `extends`, resolved from the project root. The
  environment is sandboxed and strict, so an unknown code, field or part
  is an error naming the template's line, and `luria lint` renders every
  view so a broken template fails its own branch.
- `match(pattern)` in a view: every match of a path pattern as a row
  mapping each named node to its document, as in
  `{% for r in match("(c:CLAIM)<-[:concludes]-(g:ARG)") %}`. The pattern
  is one `luria.yaml` declares, by name, or one written inline in the same
  syntax and checked against the schemes the same way.
- `retired-transclusions`, a lint warning: a template line that
  transcludes a document whose status is its scheme's `retires_on` (its
  body, a part or its summary), named with its successor. Acknowledge it
  in the template, with `{# inactive-ok: CODE — why #}` on the line or the
  line above. `lint.fail_on` can promote it.
- `luria site` shows "Rendered into" on each document a view reads.
- A view can be pinned, so its output stops moving once it is published.
  `pin: true` registers the pin. `luria views --pin NAME` renders the view
  and endorses what it read into `views.lock.json`. After that, `luria
  index` leaves the output alone, and the `view-drift` lint warning names
  each document whose quoted values have changed since. Only what the view
  read is compared, so an edit to a part it does not quote is not drift.
  `luria views` lists every view and whether its pin holds.
- `jinja2` is a new dependency.

### Fixed

- A view's output is a generated file. Before this, the citation scan
  reported a retired code in a rendered view at a line nobody could
  annotate.

### Added

- More of the configuration reaches a view template: each scheme's
  `render` kind on `schemes()`, `chains()` and `views()` with their
  outputs, and `paths()` for the status reports, the record description
  and the configuration reference. This repository's `CLAUDE.md` uses
  them to derive its "never edit a generated file" list in the template.
  A test holds that every file `luria index` writes falls under a path
  the bootloader names.

### Documentation

- This repository's `CLAUDE.md` is now a view ([ADR-130](record/decisions.d/ADR-130.md)), rendered by
  `luria index` from `record/views.d/CLAUDE.md.j2`. The hand-written map
  stays prose in the template. A new "Principles in force" section lists
  the active design principles, derived from the record. Edit the
  template, never `CLAUDE.md`.

### Added

- **Path patterns** (`patterns:`): a named relation between documents that
  no single field holds, in Cypher's pattern syntax. For example,
  `(b:CLAIM)<-[:concludes]-(i:INF)<-[:premise_of]-(a:CLAIM)` relates a
  claim to the claims it follows from, through the inference that
  concludes it.
  - Node labels are schemes and edge types are reference fields. A hop
    holds when the relation does, read from either side.
  - The subset: one label per node, `|` between fields, variable length
    (`*`, `*2..`, `*..3`), property maps such as `{status: 'Active'}`, and
    `WHERE NOT` followed by a fixed path. `MATCH`, `RETURN`,
    `OPTIONAL MATCH`, undirected and named edges, shortest paths and writes
    are refused at load, by name.
  - Labels, hops and properties are checked against the schemes when
    `luria.yaml` loads.
- A chain's `relation` or `sibling` may name a pattern in place of a field.
  - The step reads like a field: the first node nests under the last.
  - Its page names the document each step went *through*.
  - A chain `invariant` covers pattern steps.
- `examples/argument-map`: claims, inferences and objections, with one
  chain over every step and one that drops steps an objection challenges.
- `luria facts` prints `pattern(P)` for each declared pattern.

### Changed

- `lark` is a new dependency; luria parses patterns with its own grammar
  for the subset.

### Fixed

- A chain page names a step's other parents by the relation that holds
  them. It said "also extends" whatever the chain walked, so a chain over
  `objects_to` or `supersedes` asserted a relation nobody declared. The
  word is the relation's `label` when one is declared, else its field name,
  with one clause per relation when several hold the extra parents. A
  record that labels its relations will see the label: a lineage over
  `extends` labelled "Carries further" now reads "also carries further".

## 2026-10-12

### Changed

- **Breaking:** configuration is the only source of relation semantics.
  No relation is supplied by the code:
  - The successor is an ordinary reference a scheme declares, and
    `successor`, `retires_on` and the new `influence` are roles that point
    at declarations. They are unset unless set, and config load refuses
    one naming an undeclared reference or a status word the vocabulary
    lacks.
  - `influenced_by` is read as a relation only where a scheme declares
    it. The index renders "shaped by" from the reference the `influence`
    role names.
  - Run `luria upgrade explicit-relations` once. It writes down what
    older versions supplied, using the narrowest targets the record's
    own values support, and refuses rather than guesses.
- A reference may name declared remotes as targets (`scheme: [LIT, ARXIV]`).
  A remote code in such a field passes as a citation the remote machinery
  verifies.
- `luria new` no longer has an `--influenced_by` flag of its own; a
  declared reference is a flag like any declared field. Its fallback
  document puts the placeholder value on the scheme's axis, or nowhere.
- The site page reads an `influenced_by` backlink as `Cited as
  “influenced by” by`, like any declared reference.

### Fixed

- `statuses.set_status` replaced only a literal `superseded_by:` block,
  so a scheme with a renamed successor field got a duplicate key. It reads
  the scheme's `successor` role now. `luria migrate`'s tombstone and the
  status repair use the scheme's `retires_on` word instead of a literal
  `Superseded`.
- The unique-field finding no longer tells a scheme with no `successor`
  role to name the survivor in an empty field.

### Fixed

- A document rewritten inside one process is read again even when the
  rewrite keeps its size and the clock is too coarse to move its mtime.
  Every write luria makes now goes through `luria/writes.py`, which drops
  what the parse, listing and number caches hold for that path. Writing a
  scheme document also bumps a generation that the facts, every solve
  over them, and the reference scan are keyed on. Before, a fixer that
  wrote and then read back in the same run (`luria link --fix`, `repair`,
  `migrate`) could read the old document.
- luria runs again where git is not installed, as 0.36.0 did. The logic
  core's HEAD baseline treats a missing git as no repository instead of
  crashing.

### Added

- CI builds the wheel, installs it into a clean environment and runs
  `tools/wheel_smoke.py`. The smoke test checks that every
  `luria/logic/*.lp` ships and loads, and that the installed CLI lints an
  example with git and without.

### Changed

- `LURIA_TIMINGS` lines give the CPU time of the thread that ran each
  phase beside its wall-clock time, so waiting for the interpreter under
  the render pool reads as waiting rather than as cost.
- The logic core's fixed cost per command is smaller. Rule files are read
  once per process, a config load runs two consistency solves instead of
  three, and whether HEAD has moved is read from `stat`s of the git
  directory instead of a `git rev-parse` per read of the facts.

### Changed

- Which acknowledgement answers for which citation is decided by
  `luria/logic/acknowledgements.lp`: an `unresolved-ok` for a code naming
  nothing, an `inactive-ok` for a retired document, otherwise a
  `mention-ok`. So is which annotations no longer apply, and what a
  malformed one leaves unacknowledged. The reference-status report and
  its lint rows are unchanged. Finding citations in prose stays in Python.

### Added

- `LURIA_TIMINGS=1` prints how long each phase of a run took to stderr:
  the facts read, each logic program solved, and the command as a whole.
- `tools/parity.py` prints each step's wall-clock time for both builds and
  their ratio; `tools/config_parity.py` checks that a candidate build refuses
  a broken `luria.yaml` exactly as the baseline does.

### Changed

- The cross-scheme checks run when `luria.yaml` loads are decided by
  `luria/logic/consistency.lp`, through `luria/consistency.py`. They cover a
  reference naming an undeclared scheme, a converse that is missing, points
  elsewhere, is not mutual or is single-valued, an invariant one end cannot
  hold, and a chain over a missing scheme, field, facet, output or
  invariant, or over a relation that leaves its scheme. Every refusal is
  worded as before and the first is the same one.
- The logic core builds only the fact families its programs read, each
  program naming them in a `% facts:` line, and builds them once however
  many threads ask. `holds` is emitted only for fields an invariant names.
  The HEAD baseline the converse fixer reads comes through one
  `git cat-file --batch` rather than a process per file. On the anthology
  this took `luria index`, `luria reports` and `luria lint` from slower
  than 0.36.0 to faster.

### Fixed

- A symmetric relation that crosses schemes is read on both of its sides,
  so `luria link --fix` no longer appends a duplicate edge on every run
  ([#358](https://github.com/dmarx/luria/issues/358)). The converse decisions are now made by clingo rules, which keep
  a pair's two sides apart by side rather than by field name.

### Changed

- What `luria link --fix` writes, removes or refuses to touch for a
  declared converse pair is decided by `luria/logic/converse.lp`. Its
  findings and edits are otherwise unchanged; the Python that decided them
  is gone.
- `luria facts` also prints `head_value(S, F, C, X)`: what each document
  declared at HEAD in a converse-paired field, the baseline the fixer
  reads change against.

### Changed

- The invariant check (unbound relations and unbound lines) is decided by
  clingo rules, `luria/logic/invariants.lp`, over `luria/logic/relations.lp`,
  which reads each declared relation from both sides. Findings, their order
  and their wording are unchanged; the Python walks they replace are gone.
- `luria facts` also prints `holds(C, F, V)`: each frontmatter value as the
  set member the invariant check compares (stripped, a derived alias read as
  the code it names).
- The facts and each program's answer are read once per run while the
  documents are unchanged, rather than once per question.

### Added

- `luria facts` prints the record as clingo facts: the schema (`scheme`,
  `ref`, `ref_target`, `ref_converse`, chains), every document (`doc`,
  `status`, `value`), the codes each reference holds (`ref_value`) and the
  typed graph (`edge`). Its output is a program clingo reads as it stands,
  so the record can be queried with rules of your own. It is the first step
  of moving luria's graph decisions to a logic core (ADR on a logic core in
  clingo).
- `clingo` is a dependency.

### Changed

- `luria export` builds its `fields` table from the same rows as the facts,
  so the two cannot describe a document differently.

### Added

- A reference may name several schemes: `scheme: [LIT, CASE]` accepts a code
  from any scheme listed, and a finding names the whole union ("is not a LIT
  or CASE code"). A single string still means one scheme, so existing
  configs are unchanged. A converse is a field of the same name on every
  scheme listed; `luria link --fix` completes each one. A chain walks the
  relation only when the chain's own scheme is its sole target ([#160](https://github.com/dmarx/luria/issues/160)).

### Changed

- `examples/constitution` lets `overrides` name another boundary as well as
  a practice.

### Removed

- `relations.converse_scheme_of`, which had no callers and could not answer
  for a field naming several schemes.

### Documentation

- `docs/project-memory.md` describes multi-scheme references under typed
  relations. The constitution example's README now names its config file
  correctly (`luria.yaml`, not `luria.toml`).

## 2026-10-05

### Fixed

- `luria concretize` no longer writes a second `number:` key when a temporary document already carries a hand-written one such as `number: tmpabcde`. The writer replaced only an empty or numeric value, so it inserted `number: N` above the stale line, and the duplicate key then failed the lint on the trunk. `luria repair` populating a numbered document had the same gap ([#355](https://github.com/dmarx/luria/issues/355)).

### Added

- The lint now reports a `number:` on a temporary document as a violation. The number is assigned at merge ([ADR-049](record/decisions.d/ADR-049.md)), so the field is always wrong there, and the lint catches it on the branch instead of on the trunk after concretize. `luria repair` removes the line ([#355](https://github.com/dmarx/luria/issues/355)).

### Fixed

- `source-mismatch` no longer fires when the recorded and upstream titles differ only in spelling: TeX math and symbol commands (`$O(n^2)$`, `$\mu$P`), TeX or Unicode accents, Unicode superscripts, or Greek letters against their names. A nickname or a trimmed subtitle is still a mismatch ([#340](https://github.com/dmarx/luria/issues/340)).
- A `source-ok:` that only excused such a spelling difference is now reported as excusing nothing, and can be removed ([#340](https://github.com/dmarx/luria/issues/340)).

### Fixed

- `luria new` refuses a flag the kind would ignore (`luria new changelog --title`, `luria new adr --name`) and names the flags it does take, instead of dropping it silently ([#330](https://github.com/dmarx/luria/issues/330)).

### Fixed

- The duplicate-frontmatter-key check now asks the YAML parser instead of scanning lines. It reports a key repeated in another spelling (`"title":` after `title:`) or inside a nested mapping, and names the line ([#240](https://github.com/dmarx/luria/issues/240)).
- Journal entries (devlog, changelog) get the frontmatter shape check scheme documents already had: HTML comments and duplicate keys ([#240](https://github.com/dmarx/luria/issues/240)).

### Added

- `forbidden_when` on a field, the mirror of `required_when`. It takes the same one-field condition, and a document carrying the field while the condition holds is a violation. Contradictory declarations are refused at load: always required, a value in both lists, or a field with a `default` ([#191](https://github.com/dmarx/luria/issues/191), [ADR-125](record/decisions.d/ADR-125.md)).

### Changed

- The built-in `superseded_by` is now forbidden while `status` is the scheme's `active` word. An in-force document that names its replacement fails `luria lint` in every record, with no config ([#191](https://github.com/dmarx/luria/issues/191)).

### Fixed

- **`luria new --help` shows help** ([#328](https://github.com/dmarx/luria/issues/328)). It lists the kinds this record
  scaffolds — read from `luria.yaml`, lower-cased (`luria new rfc`) — and
  the flags each one takes; `luria new KIND --help` shows one. The
  declared-field catch-all had been taking `--help` as a field named
  `help` and refusing it. The refusal for an unknown flag no longer lists
  a scheme's declared `status` or `tags` twice.

### Fixed

- **A fresh record lints with no findings** ([#331](https://github.com/dmarx/luria/issues/331)). `luria init` plans
  `CLAUDE.md` from the config, so a record with no principles scheme is no
  longer sent to a `docs/design-principles.md` it will never generate; it
  writes each fragment directory's target (`CHANGELOG.md`) with its insert
  marker, so the first `luria collect` works; and `spent-upgrades` is
  reported only in the record that ships the upgrade code, the one place
  its remedy can be taken.
- `luria collect` names a missing target and what writes it, and a target
  with no insert marker, instead of raising `FileNotFoundError` or a bare
  `ValueError`.

### Added

- **Promote a vocabulary to a scheme** ([ADR-124](record/decisions.d/ADR-124.md)). A new
  `promote_vocabulary` migration operation files one document per value
  (its old spelling kept as a unique `slug:`), turns every field that drew
  from the vocabulary into a reference, and rewrites the documents' values
  to codes. What a reference cannot carry (`default`, `groups`, a
  derivation, an `alert`) is refused rather than dropped, as is a status
  vocabulary.
- **A reference field accepts a derived alias** ([ADR-088](record/decisions.d/ADR-088.md)). `area:
  AREA-runtime` is the same reference as `area: AREA-001` for the lint, the
  views, chains, invariants and `luria relate`; `luria link --fix` leaves it
  as written and writes a missing converse in that spelling. A promoted
  scheme derives its alias from each value's old spelling, so documents keep
  reading `AREA-runtime` instead of an opaque number.
- **References can be grouped like vocabulary fields.** `group: true` on a
  reference, or naming it as a scheme's `axis`, gives each target document
  a page listing the documents that cite it, titled and described by the
  target. Promotion keeps the field grouped, so its views survive.

### Fixed

- `luria new migration` scaffolds a YAML spec. It still wrote TOML after the
  config moved to YAML, which `luria migrate` read as a single string.

### Documentation

- A how-to for promotion; `concepts/vocabularies.md` and `modeling.md`
  explain when a vocabulary is really a scheme. `modeling.md` no longer
  points at a `statuses.yaml`.

### Documentation

- **Relations stated in prose, and relations that must be explained, are
  documented where a reader looks for them.** The concepts page on
  relations gains a section on holding a relation twice, as frontmatter
  and as prose, and on why an unexplained relation is a question about the
  relation as well as the prose. The relations how-to says what to write
  when explaining a relation, and what to do when reading turns up nothing
  to write. `luria link` in the CLI reference describes its third job,
  pushing a `ref::` statement up into frontmatter. The lint's warning list
  no longer says the sites are only in the reports, since [#335](https://github.com/dmarx/luria/issues/335) prints them.
  `explain:` gets prose in the configuration reference, and `cited` is now
  the spelling the docs lead with.

### Changed

- **`explain:` no longer counts a reference entry as an explanation.** A
  citation inside a bibliography line (`Kingma et al. (2014), LIT-001 —
  ARXIV-1412.6980.`) names a work and says nothing about it. At either
  strength, a code cited only there is now `unexplained-relations`, and the
  row gives the entry's line. Under `stated`, the fixer no longer writes a
  statement after one. An entry followed by a sentence about the work still
  counts. Records that open each document with a reference line will see new
  findings: on the anthology, 590 of 1427 explained relations
  ([ADR-123](record/decisions.d/ADR-123.md)).

### Added

- **`luria/bibliography.py`, a standalone reference-entry detector.** It
  judges each paragraph or list item by shape, never by heading: an
  author/year lead or a classic author list, identifiers, title and venue,
  and how much lower-case prose is left over. `regions(body)` returns the
  spans of the entries.

### Changed

- `explain:` on a reference field takes a strength. `explain: true` (or `cited`) now asks only that the body cite each code the field holds, and takes the citation as serving the relation, so the only finding is `unexplained-relations` for a code the prose never mentions. `explain: stated` is the stricter form that shipped as `explain: true`: each citation also needs a `ref::` statement (`unannotated-relations`, which the fixer writes). Any other value is refused at config load.

### Fixed

- **`luria lint` no longer crashes on a DOI cited by its code.** 0.33.0's
  relation survey split a `-` tail off every code before it asked whether
  the code was local, and a DOI composes with `:`
  (`[DOI:10.1109/72.238311](https://doi.org/...)`), so any record citing
  one that way died with an `IndexError`, with nothing opted in. The
  anthology is such a record. A remote code is now read as it is.

### Documentation

- `concepts.md` shows status meanings declared as a vocabulary in
  `luria.yaml`, not in a `statuses.yaml`, and scopes "answered where it is
  raised" to warnings that have an acknowledgement directive.
- `how-to/relations.md` no longer redeclares the built-in `superseded_by`;
  `required_when` is shown on a field of your own.
- `concepts/record-model.md` is folded into `concepts.md` and
  `concepts/governance.md`.
- `contributing/documentation.md` states the citation rule in its general
  form: make mutable premises explicit dependencies.
- Proposed design principle: *Make mutable premises explicit dependencies*.

### Changed

- **`luria lint` names where a status finding is, not only how many.** The
  `retired-citations`, `unresolved-codes` and `foreign-temp-codes` rows used
  to give a per-code count and point at `luria reports` for the sites. That
  meant a second command, and a generated file to read, before anything
  could be fixed. Each row now lists every unacknowledged citing site as
  `path:line` beneath it. The sites are continuation lines of their row, so
  `baseline` and `fail_on`, which count rows, count exactly what they did
  before. `luria reports` is unchanged.

### Added

- Relations stated in prose ([#333](https://github.com/dmarx/luria/issues/333)). A comment directive in the `ref::` namespace, named by a reference field, `<!-- ref::extends: LIT-007 -->`, states that this document holds that relation. A misspelt field is reported. It uses the same grammar as every acknowledgement, so line, `-block` and `-file` scope, `— reason` and `until <date>` all apply. Any reference works, declared or built in. `[[extends::LIT-7]]` is shorthand that `luria link --fix` expands into the link plus the statement. A stated relation missing from frontmatter is the new `unrecorded-relations` warning, and the fixer writes it.
- `explain: true` on a reference field asks for each code the field holds to be explained in the body, either by a citation within a statement's scope or by the statement's `— reason`. `unannotated-relations` (the fixer writes the statement after an existing citation) and `unexplained-relations` (a report) cover the two ways that can fail.
- `bad-annotations` reports a statement the record cannot hold: a field the document does not hold, an argument that is not a code, a code naming no local document, a code in the wrong scheme, or a contradiction of a single-valued field.

### Changed

- Directive names may open with a `namespace::` and contain `_`, so a statement can be named `ref::extended_by`. A reference field whose name ends in `-block` or `-file` is now refused at config load, since it would read as a scope suffix.

### Fixed

- A markdown link with a title (`[X](path "title")`) was invisible to the link-target check, the remote hand-link check, view-citation retargeting and the site's frontmatter link rewriting. All four now read it.

### Documentation

- The relations how-to gains a section on stating a relation where you explain it, and the directive vocabulary lists relation statements.

## 2026-09-28

### Documentation

- **Documentation organized by reader intent.** A shorter README, and new
  tutorials (a governed RFC process, chains, adopting an existing corpus),
  concept pages, and how-to guides (relations, chains, findings,
  merge-time allocation, journals and fragments, remotes, publishing, CI)
  under `docs/`. They are placed alongside the existing pages on the one
  docs map, `docs/README.md`. Every tutorial and how-to recipe was run
  verbatim against the current CLI.
- `docs/cli.md` documents `luria ack`, lists the `foreign-temp-codes`,
  `unbound-relations` and `unbound-lines` warning classes, and no longer
  calls a broken relation invariant a violation or says the lint writes
  the remotes lockfile.
- `concepts.md`, `modeling.md` and `project-memory.md` no longer claim the
  status words are fixed in a `statuses.yaml`: each scheme declares its
  own in `luria.yaml`.
- The docs map gives each overlapping page an explicit role, and
  `project-memory.md` is framed as one application of Luria rather than
  its definition. `contributing/documentation.md` states the citation rule,
  the concept / how-to / reference boundary, and that recipes are run
  verbatim before they merge.

### Fixed

- **The published site titles every page again.** Quartz 5 parses
  frontmatter only in its `note-properties` plugin, which the generated
  config left out — so every page was untitled: search results listed as
  blank cards, graph nodes were labelled with their paths, the explorer
  showed filenames, and each page's YAML rendered as a paragraph above it
  (`anthology-of-the-sota#271`). The plugin is now configured, and every page
  is titled `CODE: title` — a generated view by its first heading.

### Changed

- **A record's facts are Quartz properties, not a table luria draws**
  ([ADR-121](record/decisions.d/ADR-121.md)). `luria site` composes each page's frontmatter — status,
  version, issue, influences, vocabulary values and typed edges both ways,
  under a reader's label — and Quartz's properties panel renders it. The
  links are root-relative wikilinks, so the typed edges also reach Quartz's
  graph and backlinks. The date is no longer repeated: Quartz shows it from
  `date:`.

### Removed

- The record table under each title, and `site.record_line`, replaced by
  `site_page.properties`. The heading the title repeats is dropped from the
  staged body, since Quartz draws the title itself.

### Added

- **`unbound-relations` and `unbound-lines` are lint classes** ([#311](https://github.com/dmarx/luria/issues/311)). A relation
  that declares an `invariant:` asserts its two ends have something in common;
  where they do not, the row now reaches the lint instead of only the report.

  ```yaml
  lint:
    baseline:
      unbound-relations: 5
  ```

  Two classes rather than one, because they are not the same strength and
  `unbound-lineage.md` already says which is weaker: an unbound **edge** is two
  documents joined directly with nothing in common, while an unbound **line** is
  a whole sequence with no value common to every member — which happens while
  every single step is expressed, since a component's intersection only shrinks
  as the component grows.

  Each row names the documents, the field, what declared the invariant and what
  each side actually holds, because the lint prints lines and not tables and a
  reader has to be able to choose between the two readings without opening
  either file.

### Changed

- **An invariant can be declared over a residue.** Until now the unbound
  findings were a report and nothing else — no class, so `lint.fail_on`,
  `lint.mute` and `lint.baseline` all passed them by, and declaring an
  `invariant:` had no build consequence at all. That made it all-or-nothing:
  assertable only over a corpus already at zero.

  [#311](https://github.com/dmarx/luria/issues/311) proposed an `unbound-ok:` directive for this, which `ADR-049` had
  already rejected on the grounds that a row has exactly two readings — the
  invariant is missing, or the relation is wrong — and never a third. **A
  baseline asserts something different from a directive**: not "this row is
  fine" but "this record has *this many* rows it has not resolved." One is a
  claim about a relation, the other about the backlog, and the second is the
  one a project wanted to make. No row is retired, so `ADR-049` stands
  unamended.

  Adopters already declaring an invariant may see new warnings. Measured
  downstream on `anthology-of-the-sota`: 0 unbound relations and 1 unbound
  line, which had been in its report all along and never in its lint.

### Added

- **`luria ack`** — write an acknowledgement directive from the scan rather
  than from recall ([#308](https://github.com/dmarx/luria/issues/308)).

  ```
  luria ack                                   # what could be acknowledged
  luria ack ADR-012 --reason "the decision this page replaced"
  luria ack ADR-012 --reason "..." --scope file --until 2026-12-01
  ```

  The code, the directive name (`inactive-ok:` for a retired document,
  `unresolved-ok:` for a code that resolves to nothing), the comment syntax and
  the line all come from `ref_status.Scan` and the file itself. **The reason is
  the one thing a person supplies**, and the command refuses without it.

  Acknowledgements are the escape hatch under `lint.fail_on`, which makes them
  the one place a mistake is silent: an unresolvable code inside an HTML
  comment is not the finding an unresolvable code in prose is. Four directive
  failures in one day of filing work downstream were all transcription errors
  between a report that had the right answer and a file edited by hand — one
  vouching for a document no longer retired, one naming a code that did not
  exist, one stale on arrival over an `Active` document, and one citing a
  number before it was allocated.

  **The refusals are the feature.** Three states have no acknowledgement to
  write, and each now says which:

  - a document **in force** — the directive would be a `stale-directives`
    finding the moment it landed;
  - a code **nothing cites** — it would govern nothing;
  - a citation **already covered** — a second directive is noise.

  Called with no code it is a report: every row an acknowledgement could take,
  with its sites, printed where it is about to be used. It writes nothing.

  Line scope by default, because an acknowledgement is a claim about that
  sentence; `--scope file` is offered rather than guessed, and lands below
  frontmatter, since a comment above the opening `---` is not a comment.

  There is deliberately **no bulk mode and no `--fix`**. A generated reason
  vouches for nothing, which is the failure the directives exist to prevent —
  and it is not in `luria repair`, whose contract is that a second run changes
  nothing, which a judgement can never satisfy.

### Added

- **`foreign-temp-codes`** — a temporary code cited in this tree that no
  document in it mints ([#309](https://github.com/dmarx/luria/issues/309)). The branch-side guard: `concretize --check`
  guards the trunk, and `legacy-spellings` reports the aftermath once it is too
  late to be cheap.

  A temp code belongs to the contribution that created it. Cite another
  contribution's and the reference resolves for exactly as long as both
  branches are open — then the other merges, its code is numbered, and yours
  names a spelling the trunk never saw. Downstream that shipped three dangling
  references one day and sixteen the next, clean lint both times.

  The rule is local: no git, no network, no knowledge of other branches. A temp
  code nothing here mints is another contribution's or a typo, and both are
  defects. Warn-first and in `FAILABLE` like every other class, and a better
  candidate than most for `fail_on` — unlike a retired citation there is no
  legitimate reading, and the window in which the mistake is invisible closes
  on somebody else's schedule.

  `luria reports` grows the matching section, so the sites stay findable.

### Changed

- **`unresolved-codes` no longer reports temporary codes**, which now go to
  `foreign-temp-codes` instead. They were always in that class — a foreign temp
  code resolves to no document — but read as one of the three things that class
  mixes, and its remedy is not "acknowledge or fix" but "wait for the other
  branch or stop citing it".

  Partitioned rather than duplicated, deliberately: two counts of one defect
  make neither of them mean anything. `ref_status.dangling()` and
  `dangling_acknowledged_count()` take a `temps` flag and the two callers select
  opposite halves.

  A project with `fail_on` or `baseline` set over `unresolved-codes` will see a
  smaller count and a new class beside it. A baseline that is now too high says
  so on the run ([#307](https://github.com/dmarx/luria/issues/307)).

- **No new directive.** An illustrative temp code in a docstring or a fixture is
  unresolved for the ordinary reason, so `unresolved-ok:` already covers it —
  measured on this repository, where the two rows the change surfaced were
  cleared by editing two existing directives.

### Fixed

- **`luria repair` now upgrades an already-concretized old spelling**
  ([#312](https://github.com/dmarx/luria/issues/312)), and the `legacy-spellings` finding names it rather than
  `luria link --fix`, which reaches one shape of three ([#310](https://github.com/dmarx/luria/issues/310)).

  The gap was structural rather than a bug in any one command. `concretize`
  applies a *pending* rename, so once the other branch has numbered its code
  there is nothing left to sweep. `link --fix` takes the bare form and is
  designed to leave a code span and an existing link alone. `repair` reported
  `repaired 0 file(s)`. Three commands, and the row belonged to none of them —
  so it was hand-edited, sixteen citations one day and three the next,
  downstream.

  `repair` is the right home because the work is mechanical: `legacy_spellings`
  already computes `CODE → CODE-NOW` from the alias table and no writer was
  reading it. Same alias gating, so a temp-shaped string resolving to no
  document — a live temp code, or prose noise — is still untouched.

  Two shapes are taken: the **bare** code, and a code inside an **existing
  link**, in the label or the target or both. A link pointing at
  `ADR-tmpxxxxx.md` is broken and a label spelling a retired name says
  something untrue; neither reads as a deliberate quotation.

  `formerly:` is skipped, as `legacy_spellings` already skips it. That block is
  the alias record rather than a citation, and rewriting it would replace a
  document's memory of its own former spelling with its current one —
  destroying the provenance the field exists to hold. In-tree the question
  never arises, since `concretize` writes `formerly:` *after* its sweep; it
  arises here because `repair` runs long afterwards. [#312](https://github.com/dmarx/luria/issues/312) flagged this as the
  thing to be careful about, having watched it destroy five documents'
  provenance during the downstream hand-fix.

### Documentation

- **A code span stays quoted, and the reason is a retraction.** The fixer was
  implemented the other way first, on an argument that looked decisive:
  `concretize._rewrite_files` is a plain `str.replace` over the whole file, so
  in-tree a sweep flattens backticks and fences too, and sparing one in
  `repair` makes the fixer disagree with the concretizer about the same text.

  The first live run refuted it, on this repository's own `CHANGELOG.md`:

  > `ADR-111` landed on main as a live `` `ADR-tmpxxxxx` `` in the example

  That sentence is *about* the old spelling. Upgraded it reads "landed on main
  as a live `ADR-111`", which is false. The concretizer would indeed have
  flattened it — which is a thing the concretizer gets wrong on the rare prose
  that quotes a code, not a licence to repeat it in a command that runs long
  after the quotation was written on purpose.

  The residue is that a quoted spelling is reported with no remedy, which is
  how a warning class becomes wallpaper. That is the status quo rather than a
  regression, and it is [#314](https://github.com/dmarx/luria/issues/314): a `legacy-ok:` directive, which is what this
  record already does everywhere a check is right to see what a fixer is right
  to leave.

### Added

- **`lint.baseline`** — a per-class standing count, so the exit code carries
  signal in a record whose warning set is not empty ([#307](https://github.com/dmarx/luria/issues/307)). A class at or
  below its number reports exactly as before; above it, the excess is a
  violation naming both figures and the rows still print. Below it, the run
  says so, and a class that has cleared entirely is reported too — the one
  state where the number is certainly stale is the one that yields no section
  and would otherwise never be mentioned.

  ```yaml
  lint:
    baseline:
      retired-citations: 7
      broken-targets: 184
  ```

  The third dial on `ADR-035`'s posture, beside `fail_on` and `mute`, and it
  exists because neither of those can say what a maintained record needs to
  say. `fail_on` fails at the first row, which a class with a legitimate
  residue can never satisfy. `mute` hides the class including its new rows.
  Only a number distinguishes *standing* from *worse*.

  A class named with a count of `0` is `fail_on` in this dial's dialect, and
  that is fine; naming a class in **both** is a configuration error, because
  one of the two numbers would have to be a lie. Naming it in `baseline` and
  `mute` is an error for the reason `fail_on` and `mute` together already are.
  An unknown class or a negative count is reported once and then **ignored for
  gating** — a dial that cannot hold a line must not bury its own error under
  every row of the class it mis-describes (`DP-1`).

### Documentation

- **Where the gap showed.** A day of filing work on `anthology-of-the-sota`
  checked every contribution against a remembered `7 warnings / 184 targets /
  0 unbound relations / 1 unbound line`, because `EXIT=0` is what that record
  returns at 7 warnings and at 20. It held four times and failed once: a stale
  directive shipped in [that record's #263](https://github.com/dmarx/anthology-of-the-sota/pull/263),
  because the summary line sits at
  the bottom of a long report and got skimmed. A baseline is that remembered
  number, written down where the tool can read it.

## 2026-09-21

### Added

- `luria new --body TEXT` hands over a document's prose: it replaces the
  template's body below the `# CODE: title` heading of a scheme document,
  the placeholder paragraph of a journal entry, or the whole of a fragment.
  A draft's `body` key does the same through `--draft`, so a tool that
  authored a whole document can file it without writing markdown itself
  ([ADR-117](record/decisions.d/ADR-117.md)). The heading stays derived from `title:` — a body that
  opens with its own is dropped rather than doubled.

### Added

- `luria export` writes the record as a SQLite database — every document
  with its frontmatter and body, one row per field value, the typed edges,
  every citation with whether it resolves and whether a directive excuses
  it, and every journal entry — at `build/record.sqlite` or `--out`,
  rebuilt from scratch each run. A generated view for asking the record
  questions, never a source ([ADR-116](record/decisions.d/ADR-116.md), [#110](https://github.com/dmarx/luria/issues/110)).

### Added

- **`luria new` accepts `--influenced_by`** on every scheme, written as the
  list of codes the index and the typed-edge module read. The field was
  standard frontmatter with no flag: it is not a contract field, so the
  scaffold refused it by name. A tool handing over a draft — strata-g's
  canvas drafts an entry from the documents it was drawn from
  ([dmarx/strata-g#813](https://github.com/dmarx/strata-g/pull/813)) — names those documents in
  exactly this field ([#301](https://github.com/dmarx/luria/issues/301)).
- **`luria new --draft FILE`** files the draft object — or every draft in a
  `luria-drafts` document — a tool wrote, each into the kind its `scheme`
  names, with the flags' validation. It is the other half of the hand-over
  above: strata-g exports the entries drafted on its canvas in exactly this
  shape ([#301](https://github.com/dmarx/luria/issues/301)).
- **`luria relate SOURCE FIELD TARGET`** writes one relation into an
  existing document's frontmatter — `influenced_by`, the successor field, or
  a declared reference field — with the flags' checks: the target has to
  resolve, a typed field takes only its scheme, a relation already present
  is reported rather than duplicated, and a declared converse is left to
  `luria repair`. `--draft FILE` files a drafts document's `relations` list,
  the canvas's hand-over for a relation drawn between two filed documents
  ([#304](https://github.com/dmarx/luria/issues/304)).

### Fixed

- **`ADR-112` v2 stops quoting the downstream lockfile's size as numbers.** It
  said **921 lines** and **305 `titles` entries** of `anthology-of-the-sota`.
  The entry count was wrong when written — measured on a branch carrying two
  entries that record's `main` did not have — and both figures have drifted
  since. The argument never used them: one file, one entry per cited
  identifier, rewritten by every contribution that files a paper, which holds
  at any size. The figures stay in the `history:` note so the old numbers can
  be traced.

### Added

- **`luria.user_agent`** — what luria announces when it opens a socket
  (`ADR-115`). Defaults to `luria/<version>`: honest about the
  software, the way `curl/8.0` is, and carrying **no contact**, because a
  URL or mailbox in a shipped default would route every user's traffic to
  whoever maintains luria. Add your own contact here if you want the
  treatment some hosts reserve for callers who identify themselves —
  CrossRef's polite pool wants a real address, and that address belongs to
  your record rather than to luria.

### Fixed

- **Luria sent `Python-urllib/3.11` from every request**, which names the
  language and nothing else and is the shape of traffic a metadata host
  rations first. All three call sites — the lint's identifier check, remote
  discovery and the reachability probe — now go through `fetch.request()`
  and carry the configured agent. They had drifted apart first: two passed a
  bare URL to `urlopen` and one built a `Request` for its `method`, so a
  header added to the obvious place would have left a third of luria's
  traffic anonymous.
- **`luria.__version__` was a hand-written `"0.1.0"`** while the package was
  at 0.28 — the exact drift `pyproject.toml` derives the version from git
  tags to prevent, reintroduced two lines into the package it was
  protecting (`#295`). It reads installed distribution metadata now, and a
  test fails if anyone writes a literal back.

### Changed

- New module `luria/fetch.py`: the one place a request is built (`DP-004`).
  A fourth call site is now `request(url)` rather than a header dict copied
  from somewhere.

### Fixed

- **A 406 from a metadata remote is now classified as `throttled` rather
  than `unreachable`** (`#292`, `ADR-114`). arXiv returns 406 and 429
  interchangeably for the same identifier seconds apart when it is shedding
  load, and the old classification meant such a refusal never tripped the
  circuit breaker in `ask` — so a sustained throttle cost one socket per
  unverified identifier on every run, against a host already rationing. That
  is the case the breaker was built for and the one it sat out.

### Changed

- The lint's report follows from the status, so an identifier in this state
  now reads `could not be checked — throttled — HTTP 406` instead of
  `— unreachable — HTTP 406`. A host that answered and declined no longer
  reads as a host that was down.

### Changed

- **A chain's page is organized by the invariant the chain declares.** Where
  `chains.<name>.invariant` is set, each value it finds becomes a section and
  the lines holding it in common are listed underneath; lines sharing nothing
  get a `Sharing no <field>` section of their own. The declaration was already
  there and already checked — the view just did not use it, so a 43-line page
  was ordered by the component walk. See `ADR-113`.
- A line is listed under **every** value it shares rather than one chosen for
  it: the invariant is what a line is about, and a line can be about two
  things.
- Grouping is **opt-in through the same key that opts into the check**. A
  chain that declares no invariant renders exactly the page it rendered
  before.

### Added

- `invariants.shared(docs, field)` — one definition of what a set of
  documents holds in common, used by the report that finds unbound components
  and by the renderer that picks a heading. A view grouping by a rule the
  check did not use would be worse than no grouping (`DP-004`).

### Changed

- **`luria lint` no longer writes `remotes.lock.json`.** It still asks about
  identifiers the lockfile cannot answer and still reports a mismatch on the
  run that adds the citation — what moved is the write, not the check. The
  lint runs on every branch, so persisting there made the lockfile a file
  every contribution rewrites (`DP-002`). See `ADR-112`.
- `DP-002` v3 — retitled from the symptom to the rule: **one artifact, one
  writer**, and the writer is wherever merges serialize. Versions 1 and 2
  said to generate the shared artifact and not where, so `ADR-049`
  (codes), `ADR-068` (views) and now the lockfile each answered that
  separately and none cited the principle. `ADR-049` and `ADR-068` now do.

### Added

- A **`resolve:` input on the `generate` action**, running
  `luria remotes --resolve` before the views so the answers land in the same
  commit. Pass it `true` only where merges serialize, for the same reason as
  `concretize:`.

### Added

- Two tags in this project's own ADR vocabulary. `docs` marks a decision the
  documentation cites, so retiring one is a signal that a page has to change
  with it — 16 decisions carry it. `load-bearing` marks a decision that fixes
  something an adopting record must *write* — a frontmatter field, a path on
  disk, the spelling of a code, directive syntax in prose — where reversing it
  invalidates records already filed rather than merely changing luria's
  behaviour; 20 decisions carry it. They overlap on 7, which is the point:
  neither is a restatement of the other.

### Fixed

- `luria site` no longer reports a link to a generated view as leaving the
  site when that view has not been rendered into the working tree. It asked
  the filesystem "is this published?", and under [ADR-068](record/decisions.d/ADR-068.md) a branch carries no
  views — so any contribution that ADDS one (a new tag value, a new scheme)
  made every link to it unplaced. The question is now answered from the views
  the record declares, which is what publishes them.

### Fixed

- The configuration reference now documents the whole schema. It was generated
  from the dataclasses and so its *rows* could never go stale, but two lists
  inside the generator were hand-kept and both had: `chains` and seven nested
  tables — `references`, `fields`, `field_groups`, tag groups, vocabularies and
  `required_when`, which is where `unique`, `alert`, `converse` and `invariant`
  are declared — had no section at all, and `lint.mute`, `lint.network` and
  `include_records` had no row. Sections now come from the dataclasses in
  `config.py` and scalar keys from `DEFAULTS`, so a table or key added to the
  schema appears on the page without anyone remembering to list it.
- Every example in the configuration reference is YAML again. The config moved
  from TOML to YAML in [ADR-098](record/decisions.d/ADR-098.md) and the examples did not follow: most were
  still `key = "value"` bodies under a mangled table header, and all of them
  were fenced as `toml`. A reader copying one got something that does not
  parse.
- The configuration reference no longer says there is no migration command;
  `luria migrate` has shipped since it was written.
- `luria.toml` in the scaffolded template's `CLAUDE.md`, decision template and
  docs index is now `luria.yaml` — three places every adopting project has
  been handed since the format changed.

### Documentation

- `luria upgrade` is in the CLI reference, with what each upgrade does and why
  every one of them is temporary by construction. It had never been documented.
- The CLI reference's account of `luria lint` is current: seven warning classes
  it did not list (`unresolved-citations`, `remote-drift`, `template-drift`,
  `broken-chains`, `one-sided-relations`, `spent-upgrades`, `unlinked-site`),
  the violations raised by the constraint checks added since it was written,
  and `lint.mute` — the dial that decides whether a finding is heard, where
  `fail_on` decides what it costs.
- [Project memory](docs/project-memory.md) and [designing a record](docs/modeling.md) cover the constraints added since
  they were written: `unique` fields, typed relations with `converse` and
  `invariant`, chains, and the `alert` a vocabulary or tag group prints with
  its own violation.

### Fixed

- `code.globs` in this repository's own config now names `examples/**/*.yaml`,
  so `luria concretize` rewrites the example configs along with everything
  else. It did not, and [ADR-111](record/decisions.d/ADR-111.md) landed on main as a live `ADR-tmp92495` in the
  knowledge-base example. Nothing complained, because a temporary code keeps
  resolving through the successor's `formerly:` — the only symptom was a
  shipped example reading as though it had been authored mid-branch. The stale
  spelling is corrected here too.

### Added

- `unique: true` on a plain field, and on a field group to say it of every
  field in the group. `luria lint` reports two documents in one scheme holding
  one value — the converse question no existing check asked, since every other
  check verifies that a pointer resolves and none asks whether two resolve to
  the same place ([ADR-111](record/decisions.d/ADR-111.md), [#165](https://github.com/dmarx/luria/issues/165)). A duplicate already retired naming its
  survivor is the resolution rather than the finding and is skipped, so a
  record that has answered this correctly needs no acknowledgement directive.
  Declaring `unique` over a field drawn from a closed vocabulary is refused at
  load: it would allow one document per term.

### Fixed

- **A vocabulary could not carry an `alert` and a `blurb` at once.** The
  nested-table discriminator ([#279](https://github.com/dmarx/luria/issues/279)) tested against an inline set of keys that
  did not include `alert` ([#273](https://github.com/dmarx/luria/issues/273)), so the first record to use both features was
  refused — with a message about a value named `values`, describing a
  different fault entirely. The allowed keys are now read off a
  `VocabularyTable` dataclass that mirrors the table, so the discriminator,
  the refusal message and the metadata cannot drift apart again.

### Changed

- A vocabulary's `alert` is declared on **the set**, in the central
  `vocabularies:` table, beside `label` and `blurb` — not on the field that
  names it. The rule an alert explains is a fact about the vocabulary, and a
  record whose three schemes name one vocabulary was otherwise writing the
  same sentence three times, which is the drift [ADR-098](record/decisions.d/ADR-098.md) centralised
  vocabularies to prevent. A tag group's `alert` is unchanged: a group is
  declared inline and has no central table to move to.

### Changed

- **A nested vocabulary's values are declared under `terms:`, not `values:`**
  — a controlled vocabulary has terms, and the old spelling collided with the
  commonest name for a vocabulary's own entries, which is what made a value
  named `values` plausible enough to need a refusal. **Breaking for anything
  written against 0.25.0**, which is the only release that carried the nested
  form; no alias is accepted, and the refusal message names the current
  spelling.

### Added

- **A config object can say what it is.** `label` and `blurb` on a
  vocabulary, a tag group, a plain field and a field group — the pair a
  relation has had since [#254](https://github.com/dmarx/luria/issues/254) — and `title` and `blurb` on a scheme, the pair
  a journal has had. `Chain` gains the `blurb` half of the one it already
  half-had. Which pair an object takes follows from what it is:
  `label` for a thing named inside a scheme, `title` for a thing that renders
  its own page ([ADR-109](record/decisions.d/ADR-109.md), [#279](https://github.com/dmarx/luria/issues/279)).
- A vocabulary describes **the set**, in the central table, so one that two
  schemes share is described once:

  ```yaml
  vocabularies:
    topics:
      label: Topics
      blurb: the primary axis of both indexes
      values:
        alpha: {label: Alpha, blurb: "..."}
  ```

  The flat form — every key a value — is unchanged, and is what a table
  without a `values:` mapping still means.

- Three render paths, so none of it is inert: a new **What each family is**
  section in `docs/record.md`; a field's or group's blurb appended to its
  contract line; and a vocabulary's own description heading each of its value
  pages, above the value's. A relation's `blurb` renders for the first time —
  it has been declarable since [#254](https://github.com/dmarx/luria/issues/254) and nothing printed it.

### Fixed

- A flat vocabulary table containing a key named `values` is refused, naming
  the fault, rather than read as a nested table — which would have emptied
  the vocabulary and reported that as no violations.

### Added

- A derived field may hold a list. `derive = "{tags}"` — one whole field, no
  index, no format spec — holds what its source holds, and `many` says so
  ([#276](https://github.com/dmarx/luria/issues/276)). Previously `many` was refused on any derivation.

### Fixed

- A derivation reading a plural source without `many` is now refused, naming
  the source's scheme and what goes wrong. It used to be accepted and
  silent: the field resolved to a list against a contract saying it held one,
  `contract.values_of` read that as no values at all, and every page the
  scheme groups by that field stopped being written with nothing failing.

### Changed

- The refusal of `many` on an indexed or text-bearing template
  (`{tags[0]}`, `LIT-{author}-{n}`) says which shapes render one value,
  rather than claiming every derivation does.

### Added

- `schemes.X.references.<field>.invariant` — the field both ends of a
  relation must share a value in, declared on the relation rather than only
  on a chain that walks it. It holds with no chain declared, and it may cross
  schemes, which a chain may not ([#272](https://github.com/dmarx/luria/issues/272)).

### Fixed

- A chain whose `relation` or `sibling` points at another scheme is refused
  when the config is read, naming the key and where the assertion belongs.
  It used to raise `KeyError` part-way through `luria index`, because the
  walker loads one scheme and the relation left it ([#272](https://github.com/dmarx/luria/issues/272)).

### Changed

- The unbound-lineage report names what declared each finding — a chain by
  name, or a relation as `SCHEME.field` — in place of the `Chain` column.

### Added

- **A vocabulary and a tag group can each carry a `alert:`, printed after
  their own violation** ([#273](https://github.com/dmarx/luria/issues/273)). A closed set's message says what is allowed;
  only the record knows whether the list is finished or merely short, and
  until now it had nowhere to say so:

      fields:
        tags:
          vocabulary: topics
          closed: true
          alert: >-
            Closed so every tag is one somebody chose, not because the list
            is finished — add a value here rather than reaching for the
            nearest wrong one.

  renders as a continuation of the finding, indented under it:

      record/practices.d/SOTA-085.md: `tags: kv-cache-paging` is not in the
      `topics` vocabulary (vocabulary 'topics') — the values are …
          ↳ Closed so every tag is one somebody chose, not because the list
            is finished — add a value here rather than reaching for the
            nearest wrong one.

  A `TagGroup` takes the same key and prints it on its `require` and
  `excluded_by` findings. A group has exactly one rule, so one alert needs no
  per-rule spelling.

  Opt-in and inert when absent: a vocabulary or group without an alert produces
  byte-identical messages to before.

### Added

- **A decision for where a directive stops being syntax.** `SHAPED_RE` matches
  a directive from its name to the em-dash, so the argument list is blanked
  before the reference scan and the reason after it is scanned like any other
  prose. That boundary is deliberate — naming a code in a directive is
  governing it, not citing it — and it is not visible from outside the parser.

  It produced the same bug twice in a week, both times while editing an
  acknowledgement to fix an acknowledgement: a governed code named in the
  reason becomes a citation that the annotation then excuses. The boundary
  stays; the rule that follows is now written where it can be cited rather
  than left in a devlog entry, which is for observations.

  Rejected: blanking the whole comment a directive introduces — it would
  swallow the genuine citations authors put in reasons, and "the whole
  comment" is what `blocks()` guesses at, so it would build a silencer on a
  guess and silence most reliably where the guess is worst.

### Added

- **`mention-ok:` — a code that is named, not cited.** Every other
  acknowledgement asserts something about a code's *state*: `inactive-ok` says
  the document is not in force, `unresolved-ok` says the code resolves to
  nothing. That is why they retire correctly, and why neither fits a reference
  that claims nothing — a specimen quoted as evidence, prose about a code's
  literal spelling, a demonstration of what a moved address looks like.

  Written as `unresolved-ok`, those go stale the day somebody allocates that
  number, for a reason unrelated to why they were written — and take every
  other code in the same annotation with them. The DP scheme is at 17 and two
  acknowledgements name the next number today, so this was a scheduled
  failure, not a hypothesis.

  `mention-ok:` covers both findings and does not retire when the state
  changes. It counts as used while the code it names is cited in its scope,
  whatever the document's state, and is still reported stale the one way that
  is about the annotation rather than the record: when nothing in scope names
  the code any more. Counted in the reports like every other acknowledgement.

  Prefer the reserved `FX` prefix where you control the spelling — it needs no
  acknowledgement at all. This is for the mentions whose spelling is the point.

### Fixed

- **A DP code left an acknowledgement in `doc_refs.py` it never belonged in.**
  The composed remote spelling on the wikilink line is blanked before the local
  scheme pattern reads it, so there was never a local reference to excuse. It
  looked otherwise only because the previous change named that code in the
  acknowledgement's own reason text, and a continuation comment line is not
  directive-shaped — so the mention the annotation excused existed because the
  annotation explained itself. The devlog entry that drew the wrong conclusion
  from it is corrected in place.

### Added

- **A stale annotation now reports what it cost.** `ref_status.scan` drops an
  annotation with a `problem` whole — `usable = [a for a in anns if not
  a.problem]` — so one stale code in a multi-code acknowledgement stops the
  others being excused too. The finding said what was wrong with the
  annotation and stopped there:

  ```
  doc_refs.py:38: annotation names DP-017, which does resolve here
  ```

  It now names the citations that lost their excuse with it:

  ```
  doc_refs.py:38: annotation names DP-017, which does resolve here — so it
  excuses nothing, leaving ADR-157 (1 site), ADR-919 (3 sites), DP-018
  (1 site) unacknowledged
  ```

  The information was always in the record — those citations show up as
  unaccounted for in the reference-status report — but nothing tied them to
  the annotation that had stopped covering them, so the finding read as a dead
  comment to sweep up rather than four acknowledgements that had quietly
  lapsed. Scoped by path and by the directive's own reach: an annotation is
  only answerable for what it actually covered.

  Still a report and not a failure ([ADR-035](record/decisions.d/ADR-035.md)): which lapsed citation is a typo
  and which is deliberate is a judgement, and the remedy is an edit to the
  annotation, not to the code.

### Fixed

- **Four deliberately-acknowledged citations had silently stopped being
  acknowledged.** `luria/doc_refs.py` carried one `unresolved-ok-file:`
  naming four illustrative codes — ADR-919, [ADR-157](record/decisions.d/ADR-157.md), [DP-017](record/principles.d/DP-017.md), [DP-018](record/principles.d/DP-018.md). When a
  principle was later written at [DP-017](record/principles.d/DP-017.md) that code began resolving, which gave
  the annotation a `problem`, and `ref_status.scan` only excuses a citation
  with an annotation that has none:

      usable = [a for a in anns if not a.problem]

  So the whole directive went unusable, and ADR-919 at three sites and
  [ADR-157](record/decisions.d/ADR-157.md) at one stopped being excused along with it. The reference-status
  report listed them as unaccounted for; nothing was wrong with them.

  Dropping the one stale code from the list restores the other three. This is
  the failure `ref_status.annotations` names in its own docstring — *"an
  annotation that silently does nothing is worse than no annotation"* — and
  the `directives that no longer apply` finding is how it gets said out loud.

### Removed

- **The three obsolete `unresolved-ok` acknowledgements of [DP-017](record/principles.d/DP-017.md)**, in
  `luria/doc_refs.py`, `luria/migrate.py` and `record/decisions.d/ADR-046.md`.
  Each was written when [DP-017](record/principles.d/DP-017.md) named no document and each claimed the code
  resolves to nothing, which stopped being true. The mentions themselves are
  left exactly as they were: all of them are in backticks, so the fixer leaves
  them alone, and each is illustrative prose that reads the same either way.

  `luria lint` reports **no directives that no longer apply**, down from 3,
  and 2 codes unaccounted for, down from 3.

### Changed

- **Eleven decisions that had shipped are now `Active`.** [ADR-089](record/decisions.d/ADR-089.md), [ADR-092](record/decisions.d/ADR-092.md),
  [ADR-094](record/decisions.d/ADR-094.md), [ADR-095](record/decisions.d/ADR-095.md), [ADR-096](record/decisions.d/ADR-096.md), [ADR-098](record/decisions.d/ADR-098.md), [ADR-099](record/decisions.d/ADR-099.md), [ADR-100](record/decisions.d/ADR-100.md), [ADR-101](record/decisions.d/ADR-101.md), [ADR-102](record/decisions.d/ADR-102.md) and
  [ADR-103](record/decisions.d/ADR-103.md) were all still `Proposed`. Every one of them arrived in a commit
  that is on `main`, every one is implemented, and not one carried a
  `status_note` or a line of prose saying why it was being held open.

  [ADR-052](record/decisions.d/ADR-052.md) already says what should have happened: a contribution carrying a
  `Proposed` decision means the merge is the verdict, and **merge flips the
  decision Active**. That step was skipped eleven times running.

  `luria lint` now reports **0 documents awaiting a decision**, down from 11,
  and the README's `needs decision` badge reads 0.

### Removed

- **53 `inactive-ok` acknowledgements that existed only because those
  decisions were `Proposed`.** Each said so in as many words — *"Proposed.
  Every mention names it as the decision this file implements… the citation
  is to the reasoning, not a claim the decision is settled."* Once the
  decisions are in force the citations need no excuse, and luria reports the
  leftover annotations as no longer applying.

### Added

- **Citations for the six decisions nothing pointed at.** [ADR-089](record/decisions.d/ADR-089.md), [ADR-092](record/decisions.d/ADR-092.md),
  [ADR-095](record/decisions.d/ADR-095.md), [ADR-096](record/decisions.d/ADR-096.md), [ADR-102](record/decisions.d/ADR-102.md) and [ADR-103](record/decisions.d/ADR-103.md) were implemented and cited nowhere —
  the code named the issue number and never the decision. They are now cited
  where each is enacted: `derive.py` and `contract.py` for the read-only rule
  and the reference hop, `directives.py` and `docs/directives.md` for
  `until <date>`, `sources.py` for the rate-limit answer, `comment_carry.py`
  and `upgrade.py` for the comment crossing, and `adr_index.py` and
  `config.py` for the one reader and the one walk — each with the test that
  covers it.

### Changed

- **`luria lint` renders the view tree once instead of twice** — 7.8s to 5.8s
  over this repository, byte-identical output. `adr_index.outputs()` renders
  every view of every scheme, journal and report, then again for each nested
  record ([ADR-078](record/decisions.d/ADR-078.md)); it is the most expensive thing the lint does. Two checks
  need it — `check_view_dirs` compares the committed tree against it, and
  `check_anchors` reads links out of the same pages — and each rendered it for
  itself.

  Both have taken a `rendered` argument since they were written, and nothing
  had ever passed one. `run` now renders once and hands the same dict to both.

- **Each record's reports scan its corpus once, not twice.**
  `reports.reference_status` read `docs = ref_status.load_docs()` and then
  asked for `scan(docs=docs)` — which is exactly what `scan()` fills in when
  handed nothing. Restating the default changed no result and only put the
  call outside the corpus-scan cache, so every record scanned itself once for
  its reference-status table and again for its pending-decisions table.

  Together these take one lint from **26 corpus scans to 10**: one per record,
  plus the badges and the lint's own status section.

### Changed

- **`luria lint` over this repository went from 33 seconds to 10.6**, with
  byte-identical output. Two scans under `directives._parse` are pure
  functions of `(path, text)` and neither was cached: `blocks` walks an AST
  to find the docstring spans a `-block` directive must treat as atomic, and
  `comment_fragments` runs the tokenizer over a Python source. They are not
  reached once per file — `_parse` re-derives both on every directive lookup,
  and the lookups are per check rather than per document. One lint called
  each **11,142 times over 451 distinct inputs**, about 25 readings of every
  file, and spent 30 of its 33 seconds inside them.

  Both are now memoized on the text itself rather than on a stat. That is
  what makes this a cache and not a staleness bug waiting for `field_edit`
  and `repair` to rewrite a document mid-run: the caller hands the content
  in, so new content is simply a new key and nothing has to remember to drop
  anything.

- **The same lint went from 11.0 seconds to 10.3** on a second pass.
  `Scheme.pattern` and `Scheme.temp_pattern` were properties that rebuilt an
  f-string and called `re.compile` on every access, and `ref_status.scan`
  reads both once per line, per scheme, per file — 911,410 and 912,206
  accesses in one run. `re` memoizes internally, so this was never 1.8M
  compilations and the win is proportionate: the cost removed is the string
  interpolation and the cache probe, on the lint's hottest loop.

  Compiled once per prefix in a module-level `lru_cache` rather than on the
  instance. `functools.cached_property` does work on a frozen dataclass — it
  writes straight into `__dict__` — but on Python 3.11, which this package
  supports, it takes a per-attribute lock, and this is read from
  `parallel.pmap`'s thread pool. The key is the prefix rather than the scheme
  because `Scheme` is frozen but not hashable: it carries dict fields, so an
  `lru_cache` over the instance would have raised on first call.

- **And from 10.4 seconds to 7.9** on a third pass — `33.1s to 7.9s, 4.2×`,
  across the three changes together. `ref_status.scan()` is called 36 times in
  one lint and 18 of those pass no arguments: identical full-corpus scans,
  fanned out through `reports.outputs` and `adr_pending.pending`, each
  re-reading and re-regexing every file in the record.

  The no-argument call is now served from a cache keyed on a
  `(path, mtime_ns, size)` fingerprint of the scanned set. Unlike the directive
  scans this one opens the files itself, so there is no content handed in to
  key on and the stamp has to be the filesystem's — which is what keeps
  `repair`, `field_edit` and `migrate` able to rewrite a document mid-run and
  read it back. A call naming its own `files` or `docs` describes a corpus the
  fingerprint does not, and is computed every time.

### Fixed

- **One reader for a document.** `read_document` caches a parse and expires
  it when the file's mtime moves — the bargain that lets `field_edit` and
  `repair` write mid-run and read back. Eleven call sites composed
  `parse_frontmatter(path.read_text(...))` and so opened documents for
  themselves, outside that bargain: `forget_documents()` cleared a cache
  half the readers were not using, and a second reader can see a different
  revision than every other caller in one run. All eleven now ask
  `read_document`, and a test over the sources keeps the shape closed.

- **One walk for a scheme directory.** `Scheme.documents()` globbed and
  sorted on every call, 24,960 times per lint; `temp_documents()` walked the
  same directory again. Both now read one listing cached on the directory's
  `(mtime, size)` — the bargain `number_of` already takes, a directory up,
  and whose docstring already said "`documents()` runs on every lint, index
  and link pass".

  Measured on two records, output compared rather than assumed:
  `anthology-of-the-sota` lint **127.6s → 20.4s**, byte-identical output.
  This record is unchanged at ~29s, because its lint spends its time in
  `tokenize` and `ast` scanning its own Python sources — a different
  bottleneck, untouched.

### Fixed

- **A comment naming a key that already carries one is no longer written
  twice.** `yaml_set_comment_before_after_key` *appends* to whatever a key
  already holds; [#262](https://github.com/dmarx/luria/issues/262) assumed it replaced, and joined the blocks itself to
  stop the second erasing the first. Nothing was erased, so the join wrote
  the first block again — visible in the config this was written for, where
  the eight-line note above `primary_topic`'s `tags` appeared twice.

  Each block is written on its own now, separated by a bare `#`.

  The completeness property from [#262](https://github.com/dmarx/luria/issues/262) passed straight through this: it asks
  whether every source line is *present*, and a duplicated line is present.
  Counting is what catches it, so the property is now stated over
  multiplicities — no line appears more often than it does in the sources.

### Fixed

- **The comment carry keeps every line, and puts each where it can be read.**
  The first pass at carrying config comments ([#261](https://github.com/dmarx/luria/issues/261)) left three gaps, all found by
  asserting the property — *every source comment line appears in the result* —
  rather than by checking examples.

  A vocabulary file's prose was emitted at the column it was written at, which
  is 0, because the file is its own document. Inlined under `vocabularies:` it
  landed flush left inside an indented mapping, documenting nothing a reader
  could see. Vocabulary comments are now recovered as text and attached at the
  depth they end up at, the same way every other block is.

  Two blocks separated by a blank line merged into one and attached to
  whatever followed — so a trailing comment on `[luria.site]` was emitted
  above `lint:`. A blank line now ends a block, and a block that a blank line
  separates from the next key is read as a trailing comment on the table it
  sits inside.

  Prose after a vocabulary's last entry was dropped outright, and a comment
  inside a multi-line value (`tags = [..., # why these two, ...]`) was skipped
  silently — the case [ADR-102](record/decisions.d/ADR-102.md) said would be *reported*. The first joins the
  vocabulary's header; the second attaches to the key whose value it is
  inside, and `_carry` now appends where two blocks name one key instead of
  letting the second erase the first.

  Measured on the config this was written for: 369 of 369 comment lines
  carried, against 352 before.

### Changed

- `luria/toml_comments.py` is `luria/comment_carry.py`. It reads the YAML
  vocabulary files as well as the TOML, and a module named for one format
  was going to be wrong for as long as it existed.

### Fixed

- **`luria upgrade yaml` no longer drops what a project wrote about its own
  config.** The crossing parsed TOML with `tomllib` and wrote the values —
  correct, because a regex in a `uid` does not survive a byte copy — but
  `tomllib` never sees comments, so every one of them went, and the command
  reported only what it had folded. Measured: 85 comment lines lost when
  this record crossed, 273 waiting to be lost in `anthology-of-the-sota`.

  Comments are now attached to the key they documented. The scheme
  vocabulary files are round-tripped rather than re-parsed, so their prose
  survives too. A comment whose key does not exist on the far side —
  `tags`, `statuses` and `tag_groups` each split into a vocabulary plus a
  field — follows the field where that mapping is unambiguous, and is
  otherwise **printed in full**, because a count says something was lost
  without saying what.

  A dotted key (`uris.title = "..."`) is read as the path it is rather than
  a key with a dot in its name, and a paragraph break inside a block stays
  inside it.

### Changed

- **The site builds on Quartz 5.** `luria site` writes one
  `quartz.config.yaml` where it used to write `quartz.config.ts` and
  `quartz.layout.ts`; the site action pins a v5 commit.

  Two things paid for the upgrade. A hover over a link in a book's contents
  list previewed the wrong section — a Quartz bug (`showPopover` reads
  `popoverInner` before its `const`, and popovers are cached per pathname, so
  every hover after the first threw before scrolling) that v5 fixes and that
  nothing in luria could reach. And v5 takes each component's position from
  that component's own config entry, so the generated `quartz.layout.ts` — 90
  lines of TSX whose only purpose was to move the graph out of the right rail
  ([#71](https://github.com/dmarx/luria/issues/71)) — collapses to two keys:

      - source: "@quartz-community/graph"
        layout: {position: beforeBody, priority: 40}

  Verified against a real build of this record rather than a fixture: 317
  pages, driven in a browser. Every contents-list hover lands on its own
  heading, the graph renders in the content column, and internal links
  resolve. No address changes — paths, anchors and slugs are as they were.

  [ADR-042](record/decisions.d/ADR-042.md) rejected v5 because v5.0.0 could not build at all, and said to
  revisit; that is amended rather than superseded, since what it decided —
  publish as a Quartz vault, paths preserved, sources withheld — is
  unchanged.

### Fixed

- **A journal entry had two addresses, and the one its own contents list
  used was not the one the page offers.** Luria wrote a durable
  `<a id="{timestamp}">` before each entry and linked that; the publisher
  put its ¶ anchor and its sidebar Table of Contents on the *heading*. Both
  resolve — but the address a reader copies off the page was not the address
  the page's own contents list used, which is how this got reported as a
  bug by somebody reading the two.

  A book's contents list and a journal's index now link the heading. The
  timestamp anchor stays, unlinked: a citation written by hand still has an
  address that does not move when a title is reworded.

### Added

- **`luria/slugs.py` — the anchor a heading answers to.** Linking a heading
  means producing the id the publisher will assign, which is
  `github-slugger`, behind both `rehype-slug` on a Quartz site and GitHub's
  own rendering. Validated against **288 headings across five pages this
  record had actually published**, which is where the two bugs in the first
  version came from: `_` is a word character (`fail_on`, not `failon`), and
  each space becomes one hyphen *after* punctuation is removed (an em-dash
  between spaces leaves `--`).

- **`luria lint` reports a fragment that reaches nothing**, not only one
  reachable by `<a name=>`. Previously ruled out because a heading's anchor
  is the publisher's and a check that guessed at it would report links that
  work; owning a slugger removed the objection, and the check is now also
  the guard on the generator — it reads the page as the generator renders
  it, so a drift between luria's slugger and the publisher's is a lint
  failure rather than a link that quietly goes nowhere.

- **`unresolved-citations`: `cite = "page"` in a record that does not
  publish those pages.** A citation's durable address is either an anchor or
  a page, and `cite` chooses; choosing the page and withholding it through
  `site.exclude` leaves every citation of that scheme's codes pointing out
  of the site. A warning — a record may publish a subset deliberately — and
  failable by naming it in `lint.fail_on`.

### Fixed

- **Every fragment link in a published record pointed at the top of the page
  it named.** The generator anchored a journal entry and an assembled
  document with `<a name="x"></a>`. A `name` is reached by a real navigation
  and nothing else, so those links resolved in the repository, on GitHub and
  in an editor preview — and not on the site the record publishes to, whose
  router scrolls with `getElementById`. **89 of the 100 fragment links in
  this repository resolved that way and no other**: every devlog entry link
  on every index, and every citation of a design principle.

  Both emitters write `id` now. One attribute, and strictly a widening —
  `id` is reachable everywhere `name` was. `luria index` repairs an existing
  record's views in one pass; nothing in a source has to change.

### Added

- **`luria lint` checks that a fragment link's target can be reached.** A
  link whose target answers to it by `<a name=>` alone is a finding, and
  `luria link --fix` rewrites the anchor. A view's is the generator's to
  fix, so a finding about one says `luria index` instead — an edit written
  into a view is erased by the next build.

  This is the one reference rule that reads generated pages — but the
  RENDER, never the committed copy. A journal index links into a journal
  book and both are generated, so a source-only scan cannot see the defect
  it exists for; and a branch carries the default branch's views, so a scan
  of what is on disk fails every pull request that touches an anchor and
  names a repair the author is not allowed to make. Handed
  `adr_index.outputs()`, the check asks what this source tree will produce,
  which has the same answer on a branch and on main.

### Changed

- **[ADR-094](https://github.com/dmarx/luria/blob/HEAD/record/decisions.d/ADR-094.md) is corrected in place and versioned.** Its measurement held —
  330 links, none of which resolved — and its stated cause did not: Quartz
  does not drop the `<a>` element, and never did. The alternative it rejected
  on that basis, "emit anchors that survive the publisher", was the right
  answer and one attribute wide. `cite` keeps its other reason, which was
  always the real one.

## 2026-09-14

### Removed

- **`[luria.site] graph`, `graph_height` and `graph_depth` are gone**, having
  never done anything. They reached `main` as schema without an implementation:
  documented in the configuration reference, accepted in `luria.toml`, parsed
  into a `Path`, and read by nothing. A project that set `graph` got its
  Quartz local graph and no explanation. They return with the code that
  implements them.

### Added

- A test that a `[luria.site]` setting is read by something. A key in the
  schema publishes itself into the generated reference, so an unimplemented
  one looks exactly like a working feature from the outside.

### Added

- **A directive can carry a deadline — `until <YYYY-MM-DD>`**
  ([#58](https://github.com/dmarx/luria/issues/58)).

  ```
  <!-- inactive-ok: ADR-028 until 2026-10-01 — revisit when the API settles -->
  ```

  After that date `luria` behaves as if the directive were never written: the
  check it silenced starts reporting again. The date is inclusive — good on
  the 1st, gone on the 2nd.

  An acknowledgement is a promise about the future, and some of those promises
  have a horizon. Without one, "circle back to this" becomes "forever"
  silently, which is the failure directives exist to prevent, one level up.

  It works on **every** directive, not just `inactive-ok`: `until` is parsed by
  the same parser that reads the name and the scope suffix, so it is part of
  the shape rather than a feature of one word. See
  [ADR-095](record/decisions.d/ADR-095.md).

- **`luria lint` reports what expired**, as its own `expired-directives`
  finding — the file, the directive, the date and the author's own reason.
  Separate from "no longer apply", because they are different facts: a stale
  acknowledgement means the subject moved under it, an expired one ran out of
  the time its author gave it. Inert must not mean invisible.

- **A date `luria` cannot read is reported, and the directive stays live.**
  `until nextweek` is a typo; dropping a suppression over one would break a
  build for a reason the message would not explain. What must not happen is a
  typo quietly meaning "forever".

### Added

- **A document-rendered scheme's sources are published as pages.**
  `record/principles.d/DP-004.md` is served at `/record/principles.d/DP-004`,
  alias `/DP-004`, exactly like a decision. `publishable()` excluded them by a
  derived rule — "are this file's links spelled for somewhere else?" — which a
  design principle answered yes to for the same reason a changelog fragment
  does. It is nothing like one: numbered, titled, statused, versioned, cited by
  code. The rule now says what it meant — a **fragment** is not published, a
  **document** rendered as a section of one is — and the assembled view is
  still published alongside. On this record, 281 → **307** staged pages.

  Their links are re-spelled on the way out, not in the repository: a
  principle's source writes `../record/decisions.d/ADR-006.md`, correct from
  `docs/` and wrong from its own page, so staging re-points each target as it
  writes.

- **`[luria.schemes.X] cite`** — where a citation of one of this scheme's codes
  points. `"page"` for the cited document's own file, `"view"` for an anchor in
  the assembled view. **Unset means what the scheme already does**, so nothing
  changes until a project sets it. An unknown value, or an explicit `"view"` on
  a scheme that assembles no view, is refused by name.

- **`luria repair` moves links a record already wrote**, not only bare
  references. Changing `cite` governs every citation written from then on and
  nothing already on disk — those are plain markdown links, which the linkifier
  has no reason to touch. The link text is left exactly as written, a link with
  no fragment is left alone, and an anchor naming no document is left alone
  rather than swapped for a dead file.

### Fixed

- **A citation of a principle now goes somewhere.** Every one resolved to
  `docs/design-principles.md#dp-N`, and those anchors are `<a name="dp-3"></a>`
  — raw HTML that Quartz's markdown pipeline drops, slugifying each heading's
  own text instead. Measured on a real v4.5.2 build: **330 links across 81
  pages, none of which resolved**, while the same links worked in the
  repository, which is why no lint had ever mentioned them.

  This record now sets `cite = "page"`; `luria repair` rewrote 98 files.
  Re-measured on the same build: **330 broken → 0**, and links to a principle's
  page **85 → 404, all resolving**. See
  [ADR-094](record/decisions.d/ADR-094.md).

### Changed

- **The config is `luria.yaml`.** One format for a system that spoke three —
  TOML for the config, YAML for the vocabularies, JSON for the lockfile. TOML
  is gone rather than deprecated. `luria upgrade yaml` converts a record: it
  parses with `tomllib` and re-encodes rather than moving bytes, which is what
  makes a regex in a `uid` survive, and it leaves the TOML in place for you to
  read the result against.

- **Vocabularies are declared once, under `vocabularies:`, and named.**

      vocabularies:
        statuses:
          Active: {label: Current, blurb: in force}

      schemes:
        ADR:
          fields: {status: {vocabulary: statuses}}
        DP:
          fields: {status: {vocabulary: statuses}}   # said once

  `status` is a field like any other, so that is the one place its
  vocabulary is named — there is no `schemes.X.statuses:` beside it, and
  writing one is a config error that says where it goes. `active:` stays
  scheme-level: WHICH word means in force is the privileged part, and it
  names a word rather than a vocabulary.

  A scheme could only point at a file beside its own records, so a vocabulary
  two schemes share had to be two files. Across the two records running on
  luria that was **four byte-identical copies** of one `statuses.yaml`, and in
  the consuming record a topic vocabulary its own ADR **decided** two schemes
  share, sitting on disk as two files whose blurbs differed in **ten of
  thirteen** entries. `Scheme.tags_yaml`/`.statuses_yaml` become `.tags`/
  `.statuses`; `Vocabulary.file` becomes `.values_by_name`.

- **`tags` is a field a scheme declares, and the axis is named.** It was the
  last thing the code knew by name. A vocabulary can now be OPEN
  (`closed: false` — the declared values give order, label and blurb; a new
  one is still just an edit to a document), and `schemes.X.tag_groups` moves
  to `fields.<field>.groups`, where a group constrains the field it is
  declared under. What is left is one key:

      schemes:
        SCENE:
          axis: worlds        # which field heads this scheme's index
          fields:
            worlds: {vocabulary: worlds, many: true, closed: false}

  A scheme naming no axis has no taxonomy and renders none — which the old
  code could not express, since every scheme had `tags` whether it wanted
  them or not. `luria upgrade yaml` writes the axis, the field and the
  moved groups for you.

- **One renderer for every field a view groups by.** `tag_order`,
  `render_categories` and `render_tag_page` are gone; `vocabularies.py`
  renders the axis with everything else. They had drifted in three places —
  the label fallback, the blurb, and whether a value the vocabulary does not
  declare appears at all — and with `tags` a declared field they wrote into
  the same directory, so they could not both stay. What is left of the
  difference is a shape the scheme chooses: the axis lists its documents
  because it is the browsing surface; every other field is a row of chips,
  because the value's own page already holds the table.

  **Published pages change once, and no path moves.** A value page's heading
  reads `# ADRs with \`tags\` \`record\`` rather than `# ADRs tagged
  \`record\``, its blurb carries the label, and a declared value nobody uses
  now gets a row reading `(0)` and a page — which the axis omitted and every
  other field already showed.

- **omegaconf types and merges the config.** `OmegaConf.merge` replaces the
  hand-rolled `_merge` over `DEFAULTS`. The cross-field checks stay where they
  were: a structured config validates the shape of a value, not a relationship
  between two, and luria's errors say more than a schema complaint would.

- **A relation carries `label` and `blurb`** (`#254`) — the two keys a
  vocabulary value already had. What a relation *means* lived in a config
  comment, which nothing could render, quote in a finding, or scaffold from.

- **`label` has one fallback instead of three.** It was `tag.title()` in the
  tag pages, `""` in the status legend and the raw value in the vocabulary
  pages, so a scheme declaring none got a title-cased heading *and* an empty
  legend cell. `vocabularies.label_of` is the one answer.

### Fixed

- **The three commands that rewrite your config no longer edit it as text.**
  `luria init`, `luria upgrade` and `luria migrate` go through
  `luria/yaml_edit.py` — ruamel in round-trip mode, so an edit is addressed by
  path and the comments you wrote survive it. Each of the three had the same
  bug in a different place, and all of them were silent:

  - `luria migrate`'s `rename_scheme` renamed nothing under YAML. It
    string-replaced a TOML section header, which a YAML key is not, and `FXL:`
    appears under `schemes:` and again under every `remotes.<R>.schemes:` —
    a sweep cannot tell them apart, and a parser can.
  - `config_paths_pass` swept paths belonging to other projects: it found the
    enclosing section with a TOML-header regex, so under YAML nothing was ever
    frozen and an unclaimed remote's own `document:` path was rewritten with
    everyone else's. Which lines are whose now comes from the parser.
  - `luria upgrade statuses` wrote dotted keys: `schemes.VP.statuses: x`
    appended to a YAML document is a key literally called
    `schemes.VP.statuses`. It now writes into each scheme's block, and
    declares the vocabulary it names.
  - `luria init --schemes`/`--journals` appended an indented block to the end
    of the file. YAML nests by indentation, so the block joined whichever
    top-level key happened to be last — a new scheme could land in `journals:`
    and every reader would agree it was one.

- **One emitter.** The TOML converter writes through `yaml_edit` too, so a
  converted config starts in the shape every later edit produces and a
  one-key change never arrives as a whole-file reflow.

- **A tag group on any field but `tags` passed every document.** The check
  read `meta["tags"]` whatever the group was declared about, so the rule
  looked enforced and constrained nothing. A group names its field now.

- **Axis values are no longer lower-cased.** That was a `tags` convention
  the code applied to every value, and it disagreed with the vocabulary
  check beside it, which has always compared the value as written. An axis
  whose values are `A` and `B` is the case it broke.

### Documentation

- Every example in `docs/` and in the `config.py` docstrings that
  `docs/configuration.md` is generated from is YAML, and `[luria.x.y]` is
  spelled `x.y` throughout.

### Added

- **A converse may live on another scheme.** `SOTA.introduced_by` holds `LIT`
  codes, so its converse `introduces` is a field on `LIT` holding `SOTA`
  codes — and `luria link --fix` completes the pair in both directions, the
  same as it always has within one scheme:

      [luria.schemes.SOTA.references]
      introduced_by = { scheme = "LIT",  many = true, converse = "introduces" }

      [luria.schemes.LIT.references]
      introduces    = { scheme = "SOTA", many = true, converse = "introduced_by" }

  The converse is looked up on **the scheme whose codes the field holds**, and
  must point back at the declaring one. Same-scheme pairs are the case where
  those coincide, so nothing about them changes. See `ADR-097`.

  The limitation this lifts was carried in `luria.toml`'s own comment on
  `NOTE.paper`: *"There is no converse on the LIT side, because Luria's
  converse must be same-scheme and this crosses."*

### Changed

- **`relations.pairs()` returns `(scheme, field, converse, converse scheme)`.**
  A signature change, internal — the one caller outside the module uses
  `converse_of`, which is unchanged — and `relations.converse_scheme_of` is
  new beside it.

### Changed

- **A rate limit is no longer retried.** `_fetch` made three attempts with a
  3s→6s backoff, so under a sustained throttle every identifier paid **9
  seconds** to reach the `throttled` it already had after the first request.
  It now asks once. See `ADR-096`.

- **`Retry-After` is honoured instead of formatted.** The header was parsed
  and then spent only on the message string — the one piece of scheduling
  information a throttle carries, thrown away. A wait at or under 10s is now
  waited out, once; a longer one is reported rather than slept through.

- **A remote that refuses is not asked again for the rest of the run.** The
  breaker is in `ask()`, so `luria lint` inherits it: under a throttle it now
  reports `could not be checked` after one round trip per remote, instead of
  one per unknown citation.

- **`luria remotes --resolve` survives being cut off.** It asks about
  **unsettled identifiers first** — an identifier the lockfile has no entry
  for is one no run has ever settled — shuffled within each group so a single
  always-erroring identifier cannot head-block the queue, and it
  **checkpoints the lockfile as it goes**. A run that was throttled or killed
  used to write nothing at all, and walked the same order every time, so the
  same tail went unresolved run after run.

### Fixed

- **The module docstring said `luria lint` does not open sockets.** True when
  it was written; untrue since `[luria.lint] network` arrived with `"auto"` as
  its default.

### Changed

- **A document's frontmatter is parsed once per revision, not once per
  reader.** Every `Adr` construction parsed the file it names, and schemes
  are loaded once per *consumer* rather than once per run: one `luria lint`
  over a 729-document record made **16,872 frontmatter parses**, about 23 per
  document. `read_document()` caches on `(mtime_ns, size)` — the bargain
  `_NUMBER_CACHE` already takes, and the reason it is safe when `field_edit`
  and `repair` write documents mid-run and read them back.

  Measured on that record: **95s → 78s**, output byte-identical.

- **`yaml.CSafeLoader` where the environment has libyaml.** `yaml.safe_load`
  silently takes the pure-Python parser, which is what runs in a wheel built
  without it — the case above, and why the parse was worth caching at all.

### Fixed

- `luria lint` now rejects HTML comments (`<!-- ... -->`) and duplicate
  mapping keys in YAML frontmatter. PyYAML accepts both (treating `<!--`
  as a key and keeping the last of two identical keys); Quartz and other
  strict parsers reject the file, so a document that looked clean locally
  could fail the downstream Pages build ([#164](https://github.com/dmarx/luria/issues/164)).
  Use a `#` comment instead.

### Changed

- Seven decisions move from `Proposed` to `Active`: [ADR-084](record/decisions.d/ADR-084.md) (a relation
  declares its converse), [ADR-085](record/decisions.d/ADR-085.md) (status is an ordinary controlled
  vocabulary), [ADR-086](record/decisions.d/ADR-086.md) (a marked region carries a derived fact in the README),
  [ADR-087](record/decisions.d/ADR-087.md) (identity is a field), [ADR-088](record/decisions.d/ADR-088.md) (a derived alias is kept, a former
  spelling rewritten), [ADR-090](record/decisions.d/ADR-090.md) (the block below a directive is a syntactic
  unit) and [ADR-091](record/decisions.d/ADR-091.md) (a stack of pull requests lands from the tip). Each is
  implemented and in use; the status was the scaffold default nobody had gone
  back to change. [ADR-089](record/decisions.d/ADR-089.md) and [ADR-092](record/decisions.d/ADR-092.md) stay `Proposed`.

### Added

- The `FX` prefix is a reserved **namespace**: no project declares a scheme
  whose prefix begins with it. `FXL` is the local fixture scheme by
  convention, `FXM` the second one where a fixture needs two prefixes at
  once, and `luria lint` refuses a declared scheme in the namespace so the
  guarantee cannot be lost by accident ([ADR-093](record/decisions.d/ADR-093.md), [#231](https://github.com/dmarx/luria/issues/231)). The match is on
  the leading prefix — `AFX` is nobody's business but yours.

### Removed

- The three `unlinted-file:` opt-outs on `tests/test_number.py`,
  `tests/test_alias_inference.py` and `tests/test_migrations.py`. Their
  specimen codes now come from `FXL`/`FXM`, so 1,038 lines of test file
  return to reference checking and the reference report's opt-out section is
  empty.

### Changed

- **The pending-decisions report groups its table by scheme (`#230`).** A
  `Proposed` decision and a `Proposed` practice are open questions for
  different readers, and an adopting record's report intermixed them — 33
  practices, two notes and two decisions in one table sorted only by date.

  Each scheme that has an undecided document now gets its own section, in the
  order `luria.toml` declares the schemes. Declaration order rather than
  alphabetical, for the reason `tags.yaml` orders topics: which family a
  reader meets first is the project's statement about itself, not something to
  sort.

  **Rendering only.** `adr_pending.pending()` already spanned every scheme
  deliberately — *"a report that covered one scheme would go quietly blind the
  day a project configured a second"* — and it is unchanged. The badge and the
  lint headline read the collector, never the rendered file, so the counts
  they publish do not move; a test pins that.

  A record with one family renders exactly as before: a heading naming the
  only scheme a project has is nesting for nothing, and luria's own record is
  one of those. A declared scheme with nothing pending gets no empty section.

  Considered and not taken: **one file per scheme.** It would break every
  existing link to the report, multiply the files a reader has to visit, and
  lose the one place that can state a cross-scheme total — which is what the
  badge publishes.

### Added

- **`derive` can follow a reference (`#233`).** A second declaration says which
  document the template renders against:

      [luria.schemes.SOTA.fields.published]
      derive = "{published}"
      from   = "source[0]"

  `from` names a reference field the scheme declares, indexed when that field
  holds several. So a fact one scheme owns — a paper's publication date, on the
  note that is about that paper — can be **read** by the documents that need it
  instead of copied into each of them.

  The template is unchanged: `{published}` still means what it means
  everywhere, and only the values it renders against move. `derive` promised
  one template language rather than a second grammar per feature, and this
  keeps that promise by adding a second *variable source*.

  **One hop, against written frontmatter.** The target's own derivations are
  not resolved first, so a cycle is impossible by construction rather than by
  detection and no evaluation order across schemes has to exist. Derivations do
  not chain; `ADR-092` records why that is deferred rather than refused.

  **The target field must be declared**, so a typo is a load error rather than
  a field that resolves to nothing on every document. Refused at load, with the
  reason named: a `from` that names no reference, a plural reference with no
  index, a scalar one with an index, and a template reading a field the target
  scheme cannot hold.

### Fixed

- **A record page for a followed derivation now says which document it reads.**
  It rendered the template alone — `{published}` — which does not say whose.

### Found

- **`concretize` rewrites references, not values**, and the lint had no rule
  relating one document's field to another's. That is why a copied field could
  disagree with its original indefinitely with every mechanical check green.
  Measured in the motivating record: eight practices carrying the publication
  date of a source they had stopped citing, two of them left behind by passes
  whose entire purpose was correcting the source list.

### Added

- **`[luria.lint] mute`** — warning classes suppressed from the report
  entirely. `fail_on` changes a finding's *consequence*; this removes it from
  the output.

  The two are separate dials, and naming a class in both is a configuration
  error rather than a precedence question: a project cannot both enforce a
  check and refuse to hear it, and guessing which it meant would make one of
  the settings a lie. A conflicting mute never hides an enforced class.

  Mutable classes are every failable one plus `acknowledged-uniformity`,
  which is not failable — a project cannot promote its own acknowledgement to
  a failure — and is exactly the standing note a project may not want
  repeated on every run. No class is exempt, which is the symmetric choice:
  `fail_on` already lets a project make any class fatal, and a tool that
  decides which of a project's own findings it may stop reading is asserting
  an authority it has not earned. `luria reports` still renders the full
  accounting either way — muting changes what the command prints, not what
  the record says.

  Like `fail_on`, a `mute` naming a class that does not exist is reported
  rather than silently suppressing nothing ([DP-1](record/principles.d/DP-001.md)).

### Added

- Optional `luria[syntax]` extra: with it installed, `-block` scope reads the
  block below a directive from a tree-sitter grammar — the smallest syntactic
  unit that starts where the block's content starts and holds the whole
  block — instead of guessing at a run of non-blank lines. The same rule in
  every language the grammar pack supports, and it can only widen what a
  directive already governed. Without the extra nothing changes;
  `LURIA_TREE_SITTER=0` turns it off without uninstalling it.
- With the extra, comments in non-Python source come from the grammar rather
  than a marker scan, so a `#` inside a shell string or a quoted YAML scalar
  is no longer read as a comment site.

### Documentation

- `docs/directives.md` describes the extra, what `-block` becomes with it, and
  the docstring case that motivated it.

### Fixed

- A `-block` directive above a Python definition now governs the whole
  docstring (`#222`). A docstring is one syntactic unit however many
  paragraphs it holds, and is treated as atomic exactly the way a fenced code
  block already was:

      # inactive-ok-block: [ADR-012](record/decisions.d/ADR-012.md) — the decision this function replaced
      def apply():
          '''First paragraph.

          A later paragraph citing [ADR-012](record/decisions.d/ADR-012.md).'''

  Before, block scope stopped at the docstring's first blank line, so a
  citation in a later paragraph could only be acknowledged with
  `-file` — far too blunt for one sentence of prose that happens to name a
  code. A directive written *inside* a docstring still does not fire: a
  docstring is not a comment.

### Changed

- `derive` is a `str.format` template rather than a `take:field` grammar
  (`#219`): `derive = "{tags[0]}"` where it used to be `"first:tags"`. One
  template vocabulary now covers a remote's URIs, a scheme's `alias`, and a
  derived field — the same spelling means the same thing in all three, and
  `derive` and `alias` render through one function.

  **A template that is exactly one replacement field returns the value, not
  its rendering.** `{versions[0]}` yields the number rather than `"3"`, which
  keeps a derived field identical to the vocabulary member a check compares
  it against. Literal text around the field — `"LIT-{first_author}"` — means
  a string was intended, so a string comes back.

  `last:` has no template spelling: `str.format` reads `{tags[-1]}` as a
  string key, not a negative index. A record using it must name the position
  (`{tags[1]}`); nothing shipped with one, and adding an extension to keep it
  would have re-opened the second grammar this change closes.

  The scalar-rename refusal narrows to where it still applies: a template
  that *builds* from single-valued fields is fine, and only a bare
  `"{year}"` under a second name is refused.

### Added

- A scheme can render a second spelling for its documents from their own
  frontmatter (`#219`):

      [luria.schemes.LIT]
      alias = "LIT-{first_author}-{published:.4}-{number}"

  `LIT-Dao-2022-074` then resolves wherever `LIT-074` does, and `luria link
  --fix` **leaves it written** — the opposite of a `formerly:` spelling,
  which it rewrites away. This recovers the interpretable identifier a
  record gives up when it adopts sequential codes.

  A collision is a violation; including `{number}` makes one impossible.
  A template that does not start with the scheme's prefix is refused where
  the config is read, since no reference scanner would find it.

- `luria repair` retires a superseded alias into `formerly:` when the field
  its template reads is edited, so a citation written the old way keeps
  resolving. The previous spelling is rendered from the last commit rather
  than stored: the record's history is git's, and a stored copy per revision
  would be the ledger this design exists to avoid.

### Changed

- Alias resolution reads a cached map instead of scanning every document's
  frontmatter per lookup. The old path was right while the only aliases were
  temporary codes nobody cites on purpose; a spelling people choose to write
  makes it hot.

### Added

- A scheme document carries `number:`, and its filename is a projection of it
  (`#219`) — the model journals have always used for `created:`, applied to
  schemes. `luria lint` reports a field and a filename that disagree; `luria
  repair` writes the field from the path where it is absent, so a record
  migrates without anyone typing a number; `luria new` and `luria
  concretize` write it for new documents.

  Nothing changes for a record that has not migrated: the filename is still
  read when the field is absent, which is what lets the field arrive without
  an upgrade to run.

### Added

- A field can be derived from another field (`#216`):

      [luria.schemes.SOTA.fields.primary_topic]
      derive     = "first:tags"
      vocabulary = "tags"

  `primary_topic` is then an ordinary field everywhere a field is read — the
  invariant a chain asserts, a facet, a report column — and is never written
  down. Writing one is a finding, unlike a derived URI, which an explicit
  template may override. `first` and `last` are the takes; the source must
  hold a list, since `first:` of one value is that value.

  Pairing `derive` with `vocabulary` is what gets "the first tag must be a
  real topic" out of the vocabulary check already written, rather than out of
  a second check to keep in step with it.

### Added

- A chain can declare `invariant`, naming the field its relations assert the
  documents share. Two findings follow, both reported rather than fatal: an
  **unbound relation**, where two documents joined directly hold no value in
  common, and an **unbound line**, where a whole sequence does — which can
  happen while every individual step is expressed. They land in a new
  `unbound-lineage.md` report.

  Opt-in, and the default matters: most relations assert no shared field. One
  joining a claim to its evidence crosses two vocabularies on purpose, and
  checking it would report every such citation as a defect.

### Added

- A chain's `relation` takes one field or several: `relation = ["extends",
  "corrects"]` walks both as one spine, the way `facet_by` already takes
  either shape. A record can then carry succession with a sign — "builds on
  the parent" and "exists because the parent is broken" are both steps in one
  line, and one relation renders them identically. The sign is which field the
  code sits in, so no reference entry gains an attribute and nothing has to
  qualify a relation. Closes [#211](https://github.com/dmarx/luria/issues/211).

### Changed

- The page header and the cycle finding name every spine relation rather than
  one — "walked from `extends:` and `corrects:`" — through a single spelling,
  since they name the same thing and drifting apart would be a small lie in
  two voices.
- A chain naming an undeclared spine relation now says which one. The message
  used to interpolate the whole value, so a bad entry in a list read as
  `` `relation = "['extends', 'corrects']"` is not a reference ``.

### Documentation

- A design principle states why a stale spelling in record prose is rewritten
  rather than acknowledged: git is the record's ledger, so a document's job is
  to be true now, and what a rewrite has to preserve is the claim rather than
  the characters. Names the corollary that makes `legacy-spellings` awkward —
  substitution is correct where a code is used and wrong where it is
  mentioned, and the mention case is fixed by writing the sentence properly,
  not by keeping the wrong one on file. Closes [#201](https://github.com/dmarx/luria/issues/201), which asked for the
  acknowledgement directive instead.

### Fixed

- A chain page nested each step under whichever step at the parent depth
  happened to precede it, rather than under the parent it actually extends.
  The page carries nesting as indentation and `lines_of` ordered the spine by
  `(depth, code)`, so the two agreed only by luck — for a single-root line
  with one parent per step, which is every chain that existed when the
  feature shipped.

  With two roots in one group, or one step with two parents, the page
  asserted a descent nobody declared, silently and in a generated file.
  Found in `anthology-of-the-sota`: Kimi Linear rendered as a descendant of
  Mamba-3, because Gated DeltaNet has two parents and the sort put the
  siblings in an order the indentation then misread.

  Steps are now emitted depth-first from each root, each directly after the
  parent it nests under — the deepest of its parents, so a step nests under
  the most specific thing it extends.

### Added

- A step with more than one parent names the others: `— also extends
  LIT-195`. A tree layout can draw one parent per node, and the edges it
  cannot draw are still declared, so the page says them rather than dropping
  them.

## 2026-09-07

### Changed

- A remote's code now relates to a set of *named URIs* rendered through one
  template vocabulary ([ADR-067](record/decisions.d/ADR-067.md)): `url` and `pin_url` are the short
  spellings of `uris.read` and `uris.bytes`, a `[luria.remotes.X.uris]`
  table names further relations, and {filename} is an ordinary template
  variable fed by the discovered lockfile map, authority semantics
  included — so a GitLab-style raw scheme with slug filenames is two
  template lines. The GitHub blob→raw rebase regex is gone, replaced by
  shipped default templates; the one behavioral change is that a `url`
  template rendering a blob-shaped URL no longer implies pinnable bytes —
  declare `uris.bytes` (or `pin_url`) instead.

### Fixed

- `luria lint` checks the standing of references to merge-allocated
  documents. `ref_status` loaded a scheme by number and matched codes by
  digits, so a temporary code ([ADR-049](record/decisions.d/ADR-049.md)) was neither a document nor a citation
  site: for the whole life of the pull request that files them, citations
  among merge-allocated documents went unchecked, and the findings surfaced
  only after the merge that concretized the codes — on the trunk, in files
  nobody was editing ([#203](https://github.com/dmarx/luria/issues/203)). `luria link --fix` had handled temporary codes
  all along; the two halves of the reference system disagreed about whether a
  temporary code is a code, and only one of them said so.

### Changed

- Five source comments cited `ADR-tmpstat1`, a temporary code that never
  named a document; the decision they meant is [ADR-085](record/decisions.d/ADR-085.md). The checker above
  found them on its first run.

  A record that spells out the temporary shape in prose — a decision that
  defines it, a README transcript, a CLI page — has illustrative codes that
  now resolve to nothing, and each wants an `unresolved-ok:` acknowledgement
  once. File them with the upgrade, not before: on the older version the
  directive excuses nothing and is reported stale.

### Fixed

- `LU-#193` linked to the *citing* project's issue 193, not the remote's. The
  prefix was inert prose and the number resolved through the local
  `issue_url`, producing a well-formed link to a different project's issue of
  the same number — which in a mature tracker exists and is about something
  else. No check could see it: the target resolved, so `broken-targets` was
  satisfied ([#194](https://github.com/dmarx/luria/issues/194)).

### Added

- `[luria.remotes.X] issue_url`, defaulting to the GitHub convention for a
  remote with a `repo`. A remote reached by a `url` template alone — an arXiv
  identifier, a ticket key — has no tracker, so its `X-#7` resolves to nothing
  and is left bare rather than pointed at the local one.

### Changed

- Every document code in the site's record line now carries the document's
  title. A code alone asks the reader to already know the record — `LIT-141`
  says nothing about what it is — and being followed by someone who does not
  yet know where it goes is the whole point of a backlink.
- A field with several values gets a bulleted list, one item per line, instead
  of values separated by center dots. With a title after each code the items
  are long enough that a line each is the only thing that reads. A single
  value stays plain: a one-item bullet is a bullet about nothing.

### Fixed

- A title containing markdown syntax is escaped where it is spliced. This
  project's own [ADR-025](record/decisions.d/ADR-025.md) is titled ``Wikilinks: `[[CODE]]` is a typed
  reference``, and two decisions cite it — unescaped, both their pages asked
  the resolver for a document called `CODE`. `|` is escaped too, which would
  otherwise end the table cell.

### Changed

- The site's record line is a two-column table instead of one line of
  `**Label** value` fragments separated by center dots. It read acceptably at
  three facts and badly at eleven — `LIT-140` ran to a paragraph of bolded
  fragments a reader had to parse before they could scan. The center dot keeps
  its job inside a cell, where it separates peers.

  The line is composed only when staging the site, so nothing about how the
  record reads in the repository changes.

### Added

- A `<!-- luria:site -->` README region, rewritten by `luria index` beside the
  badges and the citation block, carrying the URL `luria site` publishes to.
  Derived from `Site.base_url`, which needs no configuration for a GitHub
  project ([#197](https://github.com/dmarx/luria/issues/197)).
- `unlinked-site`, a lint finding for a record that publishes a site its README
  never names. Satisfied by the URL appearing anywhere in the README, prose
  link included — it is about the front page, not about the marker.
- `[luria.site] publish`, defaulting true. A record that lives only in its
  repository sets it false and the finding goes quiet.

### Changed

- The region machinery — markers, staleness-safe rewrite, README path — is one
  implementation in `readme.py`, read the same way by `badges`, `citation` and
  the new region. It had been copied three times and had already drifted in
  spelling.
- This project's README links its own site from that region instead of a
  hand-typed line, which had been sitting immediately below the region
  `luria index` rewrites.

### Fixed

- The site's record line named a document's status **twice** on every page of
  every scheme that declares a status vocabulary — which, since [#181](https://github.com/dmarx/luria/issues/181) requires
  the declaration, is every record. `record_line` had always rendered it
  through `statuses.display`; the generic vocabulary loop then rendered it
  again as an ordinary declared field. The dedicated path stays, because it is
  the only one that composes `Superseded — by X; note` out of the fields
  around the word.
- A relation with a declared `converse` rendered **twice** on the same line —
  once humanised from the field it holds, once as a backlink labelled with the
  raw field name (`**Extends** LIT-141 · … · Cited as `extended_by` by
  LIT-141`). Backlinks exist for the direction the site would otherwise lose,
  and storing the converse removes the loss. Suppressed by what the page
  actually holds rather than by the declaration alone, so a record with a
  one-sided relation still shows the edge it has while the lint reports it.

### Added

- `statuses.FIELD`, naming the frontmatter key a scheme may back with a
  vocabulary, so the two places reasoning about it as a declared field agree.

### Added

- **`luria upgrade`** — one-shot commands that carry a record across a
  version boundary. Each is temporary by construction and states what has to
  be true before it is deleted; `luria upgrade` with no argument lists them
  with those conditions. Nothing under it goes through config loading, since
  the config an upgrade repairs is the one the new version refuses to load.
- **`luria upgrade statuses`** writes the `status` declaration and the
  vocabulary file into a record that predates them.
- Lint class `spent-upgrades`: an upgrade this record no longer needs is
  dead code upstream, so the record says so rather than waiting for someone
  to remember.

### Changed

- **`status:` is a controlled vocabulary a scheme declares**, not a built-in
  axis. `[luria.schemes.X.fields.status] vocabulary = "statuses"` wires the
  field to `statuses.yaml`; the words are the project's, and every check,
  legend and page follows them.
- **A scheme that declares no `status` vocabulary is a lint violation**,
  naming `luria upgrade statuses`. An unchecked field looks exactly like a
  clean one, which is the failure the declaration exists to remove.
- The bespoke status check is gone: one bad word is one finding, raised
  where every other controlled field is checked.
- A `status:` still carrying its `— note` is read apart at the boundary
  where frontmatter is read for checking, so it is reported once — by the
  check whose finding names the repair.
- The record page lists each scheme's status words and cites the file they
  come from, instead of saying "nothing beyond the standard fields".

### Documentation

- `examples/README.md` and the shipped `luria.toml` explain that `active`
  picks the in-force word *from* the vocabulary rather than adding one.

### Added

- `luria lint` reports a prose field (`summary:`, `origin:`, `status_note:`)
  that still says what the scheme's `_template.md` says — the form's words,
  not the document's. Write it, or drop the key; an absent summary falls
  back to the title.

### Changed

- `luria new` no longer copies the form's placeholder into a prose field
  the caller did not fill (`summary:`, `origin:`, `status_note:`); the key
  is dropped and the comment above it stays as the instruction.

### Added

- A reference field may declare its `converse` — the field holding the same
  relation read backwards (`extends` / `extended_by`). `luria link --fix`
  makes the two sides agree, so a relation is stated once on whichever
  document the author was holding.
- A relation naming *itself* as its converse is what symmetry is, so
  `compared_against = { …, converse = "compared_against" }` gets the
  behaviour that used to be hard-wired to a chain's `sibling`.
- **Removing a relation propagates too.** `--fix` reads the last committed
  state to tell a write the other side has not caught up with from a
  deletion the other side is stale about, and writes or prunes accordingly.
  A relation withdrawn on one side and asserted on the other is reported and
  left alone.
- **`luria link --fix` never makes `luria lint` worse.** A repair that would
  move a document from satisfying its scheme to violating it — a
  back-reference added into a field group that permits one of two fields, a
  stale one removed out of a field the status requires — is not applied. The
  pair stays one-sided and the finding names both rules that disagree.
- Lint class `one-sided-relations`, naming for each finding whether the
  fixer will write the missing side or remove the stale one.

### Changed

- **A relation with no declared `converse` is now left entirely alone** —
  nothing completed, nothing reported. A project relying on the previous
  release's symmetric completion must add `converse` to the field's
  declaration to keep it; the change is otherwise silent.
- `broken-chains` keeps only the cycle. The one-sided finding moved to
  `one-sided-relations`, because a declared pair is one-sided or it is not,
  whether or not a chain walks it.
- A chain reads both its relations through the converse union, so a
  one-sided declaration renders correctly before the fixer runs.

### Documentation

- `docs/cli.md` covers `converse`, the add-versus-remove table, what `--fix`
  will not touch, and why an undeclared relation is left alone.

### Added

- `luria link --fix` now completes a chain's symmetric `sibling` relation:
  where one document declares a comparison and the other does not, the
  missing back-reference is written into the other document's frontmatter.
  You declare a comparison once, on the document that ran it. The directed
  `relation` is never mirrored.
- `luria link --links-only` restricts `--fix` to link rewriting — the
  behaviour it had before completion existed.

### Changed

- The `broken-chains` one-sided-comparison finding now names its remedy,
  the way `legacy-spellings` does.

### Documentation

- `docs/cli.md` covers the two repairs `luria link` performs and why
  `PATHS` narrows only the first of them.

### Added

- `[luria.chains.X] annotate = "field"` shows a second field beside each
  step's status on a chain page. A record can carry an axis the status cannot
  express — how far the *field* has converged, as against what the record
  itself asserts — and without this the page renders an agreed trunk and a
  disputed branch identically, which is the one distinction a line of work
  exists to show. Read through the contract, so a field with a `default`
  shows its default rather than a blank; a field the scheme does not declare
  is a config error ([#173](https://github.com/dmarx/luria/issues/173)).

### Added

- `required_when` is validated at load against what the scheme can actually
  say: an `on` the scheme cannot name is refused, and so is a value outside a
  closed set (the status vocabulary, or a vocabulary-backed field). A
  misspelled field and a miscased status used to be accepted and silently
  never hold — the outcome eager validation exists to remove ([#172](https://github.com/dmarx/luria/issues/172) review).

### Changed

- A condition is compared against a field's **effective** value, resolved
  through the compiled contract rather than read raw. A vocabulary field with
  a `default` is never absent ([ADR-076](record/decisions.d/ADR-076.md)), so a condition naming its default now
  holds for the documents that omit it; a list-valued field matches on any
  element. `RequiredWhen` is pure data again, so `config` no longer reaches
  into `statuses` ([#172](https://github.com/dmarx/luria/issues/172) review).
- [ADR-071](record/decisions.d/ADR-071.md)'s "a Superseded document names its successor" is a `required_when`
  on the built-in `superseded_by` field instead of a hand-written branch in
  `check_frontmatter`. One implementation, and the built-in gets the contract
  wording, provenance and record-page mention for nothing ([#172](https://github.com/dmarx/luria/issues/172) review).
- `docs/record.md` names the built-in conditional once, alongside the standard
  fields. `describe()` still lists only what a scheme declares *beyond* them.

### Changed

- A chain page renders the status *value*, not the composed
  `Superseded — by [X](…); note` display form. The successor is the next line
  on the page and the note is the argument this view leaves on the document —
  and composing it dragged a link authored in the source's frame onto a page
  that renders elsewhere, which is a thing to avoid rather than a thing to
  rebase. `status`, `superseded_by` and `status_note` being three fields is
  what makes the narrower reading available ([#171](https://github.com/dmarx/luria/issues/171)).

### Fixed

- A chain page's links pointed into the scheme's view directory, which for an
  index-rendered scheme holds a README and tag pages and never a page per
  document — so every rendered link resolved to nothing. Found by the first
  real corpus; the fixtures had checked the shape of a target and not its
  existence ([#171](https://github.com/dmarx/luria/issues/171)).
- A status note carrying a link is rebased on a chain page, as it already is
  on the index and tag pages ([#171](https://github.com/dmarx/luria/issues/171)).
- A chain page registers in `is_generated`: its job is to show a line
  including its retired steps, so scanning it reported every superseded
  document in every chain ([#171](https://github.com/dmarx/luria/issues/171)).
- A chain's relation fields are no longer read as citation sites. The step a
  document extends is superseded by construction, so `extends:` produced one
  "cites a retired document" finding per retired step, at the field whose
  whole job is to name it. Prose is unaffected ([#171](https://github.com/dmarx/luria/issues/171)).

### Added

- `[luria.chains]`: a declared relation is walked transitively and rendered
  as sequences on one page — the spine directed, optional symmetric
  cross-links alongside. Order, title and status only: the field carries the
  sequence, the prose keeps the argument ([#171](https://github.com/dmarx/luria/issues/171)).
- `broken-chains`: a succession that loops, and a comparison only one side
  declares. Both structural, neither acknowledgeable.

### Added

- `required_when`: a field can be required by another field's value —
  `required_when = { status = ["Proposed", "Deferred"] }` — so a record can
  say not only what it believes but what would change its mind. One field
  against a set of literal values, deliberately not an expression language
  ([#170](https://github.com/dmarx/luria/issues/170), [ADR-082](record/decisions.d/ADR-082.md)).
- The `fields` table accepts a declaration with no `vocabulary`: a rule about
  when a field applies needs no type, so a table declaring only
  `required_when` is a plain field.

### Added

- `template-drift`: a scheme's `_template.md` is now checked against the
  scheme's own contract — a `many` field scaffolded as one value, a scalar one
  scaffolded as a list, a required field the form never prompts for. Shape
  only; placeholder values stay placeholders. The template was the one file
  stating the schema that nothing compared to it, and it is the file every
  document is a copy of ([#169](https://github.com/dmarx/luria/issues/169)).
- `luria new` accepts a scheme's declared fields as flags — `--source
  LIT-134,LIT-140` — and writes each in the shape its contract declares. An
  undeclared flag is refused by name ([#169](https://github.com/dmarx/luria/issues/169)).

### Fixed

- `luria new` dropped a field the template did not already scaffold: the
  substitution matched nothing and the command reported success. It is
  appended to the frontmatter now ([#169](https://github.com/dmarx/luria/issues/169)).

### Fixed

- `source-mismatch` no longer reports a disagreement on HTML escaping.
  Metadata APIs serve XML and JSON, so a title arrives escaped — arXiv's Atom
  feed returns `Better &amp; Faster` — and comparing that against a title a
  person typed reported a mismatch on the ampersand. Entities are unescaped
  at the fetch rather than at the comparison, so the lockfile records what
  the title is rather than markup.

  Found by running the check on a real corpus of 186 notes, which is the only
  way it would have been found: the fixtures all had ASCII titles.

### Added

- `source-mismatch`: an identifier whose upstream title is not the one the
  document records. A citation can resolve perfectly and still name a
  different paper, and nothing looked — 53 of 139 arXiv identifiers in one
  record pointed at unrelated work and stayed green for two years.
- `source-unchecked`: an identifier nothing has verified. The case that
  matters most, since a citation is likeliest wrong in the minutes after it
  is typed, which is exactly when no lockfile has an answer for it.
- `[luria.lint] network` — `auto` (default) lets the lint ask about what the
  lockfile cannot answer, `never` is the hermetic build, `require` makes not
  being able to ask a finding, so a green CI run means the references were
  verified rather than remembered.
- `luria remotes --resolve` fetches the title behind every identifier and
  records it in the lockfile, which the lint then answers from — and adds to,
  so what it learns is committed and reviewable.
- `uris.title` and `title_re` on a remote say how to ask and how to read the
  answer. One line each for arXiv and Crossref, both in the CLI docs.
- `source-ok:` acknowledges a deliberate disagreement — a nickname the
  project prefers, a trimmed subtitle, a title that changed between versions.

### Changed

- The lockfile gains a `titles` section, preserved across `--refresh` and
  `--pin` like the others, and written by the lint as well as read.
- Fetch failures are distinguished by HTTP status: 404/410 is upstream saying
  the identifier names nothing — an answer, recorded and not retried — while
  429/503 is retried with backoff and, if it persists, reported as unchecked
  rather than written down as an absence.

### Added

- `uniform_share`, a per-scheme threshold for `inert-status`. The check
  reported only on unanimity; a scheme at 133/144 one status is a field a
  reader can predict without looking, and eleven exceptions were enough to
  silence it permanently. Defaults to `1.0` — the previous rule exactly — so
  no existing project's output changes.

### Changed

- An `inert-status` row shows the distribution behind the modal status:
  `SOTA: 133/144 at Active — 8 Proposed, 2 Superseded, 1 Deferred`. A finding
  about a proportion that prints only a proportion invites the reply that
  exceptions exist.
- `uniform_ok` acknowledges by the same rule, so what is acknowledged and
  what would have been reported cannot drift apart.

### Fixed

- A remote code in a reference field is read whole. `superseded_by:` naming
  a uid-remote document — `ARXIV-2110.08058`, `DOI:10.1145/3600006` — was
  truncated to a scheme-shaped prefix (or to nothing) before the contract
  check saw it, and failed as "names no scheme or remote" while the same
  code in prose resolved. The check always meant to admit a remote code;
  now its reader does.

### Added

- Directives in a record document's frontmatter. A reference field is a
  citation site, and the only comment the markdown scan read was an HTML
  one, so a `superseded_by:` naming a document that was itself later
  retired could be acknowledged only file-wide. A whole-line `#` comment
  inside the frontmatter is now a comment the directive parser reads, and
  its line scope reaches the whole YAML entry below it — key and list items
  or continuation lines — so `# inactive-ok: ADR-012 — …` directly above
  the field excuses the field.

### Fixed

- **`CONTRIBUTING.md` is scanned by the reference machinery.**
  `doc_refs.doc_files()` listed `README.md`, `CLAUDE.md` and `AGENTS.md` — the
  files an agent bootstraps from, which is a real category and the wrong one:
  what the reference rules care about is prose asserting the project's rules to
  a reader. `CONTRIBUTING.md` states [DP-008](record/principles.d/DP-008.md), [DP-006](record/principles.d/DP-006.md), [DP-003](record/principles.d/DP-003.md) and the
  [DP-001](record/principles.d/DP-001.md)/[DP-010](record/principles.d/DP-010.md) split almost verbatim while citing none of them, and
  nothing linked or checked its references. Those citations are now written and
  held by the lint. Second instance of this gap — the first was
  `examples/README.md`, where a hand-written link pointed at a path that does
  not exist.
- [ADR-077](record/decisions.d/ADR-077.md) records that [ADR-045](record/decisions.d/ADR-045.md)'s consequence — *"`examples/**` joins
  `template/**` in the site's exclusions"* — is no longer true, following
  [ADR-017](record/decisions.d/ADR-017.md)'s pattern: the old body stands as written and the newer decision
  is where a reader learns the state changed. [ADR-045](record/decisions.d/ADR-045.md) is not edited and not
  superseded; its decision is still in force, and only a sentence about its
  side effects aged out. The other half of that paragraph was already overtaken
  by [ADR-047](record/decisions.d/ADR-047.md).
- `CONTRIBUTING.md`'s description of `examples/` was left behind by
  [ADR-078](record/decisions.d/ADR-078.md): the views are committed and held by `luria index --check` now,
  and the temporary-tree build is about test isolation rather than about
  avoiding a committed view.

### Fixed

- **`examples/constitution`: `BOUNDARY-001` was grounded in a value that does
  not justify it.** `VALUE-003` governs the *manner* of a refusal — refuse in a
  sentence, then stop — and says nothing about which requests are refused. The
  edge was well-typed and false: `required = true` demanded a value and the
  nearest one to hand filled the slot, which is the failure mode a required
  reference is advertised to prevent, inverted. `VALUE-008` now says what the
  limit actually rests on — a cost landing on someone who was never in the
  conversation and cannot decline — and `VALUE-003` stays as the second
  ground, since it does govern the delivery.
- **`grounds` is `many = true`.** It was scalar, so a practice sitting on a
  seam between two values could name only one. `PRACTICE-006` was that case and
  carried the second as a **tag** — a tag standing in for a reference the
  schema could not express, which is [DP-016](record/principles.d/DP-016.md)'s reading. It now names both
  (`VALUE-006` for what a correction costs the reader, `VALUE-001` for the
  requirement that it happen), and the `honesty` tag is dropped rather than
  kept beside the edge.

### Added

- `test_every_section_of_the_source_says_what_accounts_for_it` — the reverse of
  the existing accountability test, and the direction that actually goes wrong.
  The forward test catches a document nobody derived; the likelier change is
  the source gaining a paragraph while nothing is written, and until now that
  left the suite green. Verified against exactly that: a planted `## Escalation`
  section with no document. A `nothing yet` block satisfies the check, which is
  the point rather than a loophole — three sections are accounted for by
  nothing deliberately, and an explicit "nothing, and nothing should" is a
  different statement from silence ([DP-015](record/principles.d/DP-015.md)).

### Changed

- **`luria index` regenerates nested records' views, and `--check` fails on a
  stale one** ([ADR-078](record/decisions.d/ADR-078.md)). `outputs()` and `view_dirs()` reach into each
  nested record under *its own* config; `run()` and `staleness()` inherit it
  unchanged. So the examples' views are **committed** now, `examples/.gitignore`
  is empty, and each example can be read here as a finished record.

  They were ignored on the argument that a committed view nobody regenerates is
  the stale projection the examples argue against — which conflated *committed*
  with *hand-maintained*. [DP-003](record/principles.d/DP-003.md)'s first rung is *derive it*, and a view CI
  regenerates on every push is derived; this project's own `docs/` are
  committed on exactly that basis. The examples being the one exception was
  [DP-016](record/principles.d/DP-016.md)'s same-shape-opposite-rules, and the gap was real rather than
  stylistic: nothing regenerated them, so committing them first would have made
  the original argument true.
- **`include_records` moves from `[luria.site]` to `[luria]`.** It says a
  project contains other projects, which generation needs as much as publishing
  — a key `luria index` had to reach into the site table to read is
  [DP-016](record/principles.d/DP-016.md)'s awkwardness. `Config.nested_records()` is the single answer all
  three callers use, because a record that is published but never regenerated
  is worse than either alone ([DP-004](record/principles.d/DP-004.md)).
- `luria site` stages a nested record from the record itself rather than
  copying it to a temporary directory and generating there. That copy existed
  only because the views were not committed.
- `luria index` names the nested records it wrote rather than folding them into
  the tally: *"…60 devlog entries, plus examples/collocated, …"*. "78 files from
  77 ADRs" is arithmetic nobody can check, and a record that silently rendered
  nothing would look exactly like one that rendered correctly ([DP-015](record/principles.d/DP-015.md)).

### Changed

- **[DP-012](record/principles.d/DP-012.md) to v2**, generalized from "one decision, one thing" to **one
  document, one thing**. Its test was always general; nothing in the wording
  said so, and a record of practices or claims would not have read itself as
  covered. Found in one that isn't: a record with no decisions in it at all.
- The principle gains a second test. The a-priori one — *could these have been
  decided differently?* — only fires when an author stops to ask. Typed edges
  ([ADR-060](record/decisions.d/ADR-060.md), [ADR-071](record/decisions.d/ADR-071.md)) supply one that arrives as friction: **an edge
  whose prose has to name which clause of its target it bears on is reporting
  that the target is two documents.** It also gains the reason not to fix such
  an edge with a qualifier — a `when:` beside a checked reference is prose in a
  data field, which is escalating emphasis one level up, and it is why
  [#141](https://github.com/dmarx/luria/issues/141) puts `when` expressions among its non-goals.
- `examples/constitution`: `PRACTICE-001` split, as the principle's worked
  case. It carried two claims that arrived in the same paragraph of the source
  — deliver the whole scope, and resolve ambiguity without escalating — and a
  boundary overriding it had to say in prose which of the two it argued with.
  The second is now `PRACTICE-010`, and `BOUNDARY-003` names it. The split
  exposed a second error: `BOUNDARY-003`'s edge to `PRACTICE-005` was dropped
  rather than repointed, because that practice licenses acting on what is
  *established* and explicitly not on what is assumed — it never permitted the
  inference, so there was nothing to override.

### Added

- **[DP-015](record/principles.d/DP-015.md)** — *an absence reads exactly like a success*. The premise
  underneath [DP-001](record/principles.d/DP-001.md), [DP-003](record/principles.d/DP-003.md)'s fail-stale rung, [DP-006](record/principles.d/DP-006.md) and
  [DP-010](record/principles.d/DP-010.md), each of which leans on the word *silent* at its load-bearing
  moment and none of which says why silence is the problem. Re-derived four
  times without being written down; a fifth time in another project
  ([SG-DP-022](https://github.com/dmarx/strata-g/blob/main/docs/design-principles.md#dp-22)). All four now cite it, so the unification is an edge rather
  than an assertion.
- An audit of the principle set for restatements, whose result is mostly
  negative and worth recording as such. [DP-002](record/principles.d/DP-002.md), [DP-003](record/principles.d/DP-003.md) and [DP-004](record/principles.d/DP-004.md)
  look like one principle and are not: [DP-003](record/principles.d/DP-003.md) is asymmetric (a source and a
  projection, so *derive it* is available), [DP-004](record/principles.d/DP-004.md) is symmetric (two peers,
  so the remedy is consolidation and "choose the failure polarity" is
  meaningless), and [DP-002](record/principles.d/DP-002.md)'s failure mode is contention, which occurs with
  no duplication at all. Every sampled citation of [DP-004](record/principles.d/DP-004.md) invokes
  divergence-between-implementations; none invokes [DP-003](record/principles.d/DP-003.md)'s remedy ladder.
  Merging them would make the advice a disjunction and cost ~130 citation sites
  their precision.

- **[DP-016](record/principles.d/DP-016.md)** — *an awkward structure is reporting a distinction the model
  has stopped expressing*. Extracted from [DP-009](record/principles.d/DP-009.md), where it was the third of
  three jobs and had **never been cited** — [DP-012](record/principles.d/DP-012.md)'s own symptom for a
  document carrying two things, firing on a principle. Promoted on its second
  substrate: [DP-009](record/principles.d/DP-009.md) found the reading in the file tree, and a typed
  `overrides` edge found it again in the citation graph, which is not a tree
  and which [DP-009](record/principles.d/DP-009.md) does not cover. [DP-009](record/principles.d/DP-009.md) goes to v2 and hands the
  clause over; [DP-012](record/principles.d/DP-012.md)'s edge test cites it as the general form.

### Added

- **`site.include_records`** ([ADR-077](record/decisions.d/ADR-077.md)) — mount a
  whole record inside another's site. Each match is staged by **its own
  config** into a temporary vault and only the finished `content/` is mounted,
  because the source-versus-view test (`link_base`) answers from the reading
  config's schemes: a parent publishing a child's files directly emits both a
  fragment and the view it renders into. One level deep, deliberately; a
  pattern matching no record is an error, a directory that is not a record is a
  quiet skip.
- `config.rooted()` — a bounded context manager that makes another project
  current and restores what it swapped, including restoring an absence.
  `load(root)` builds any config, but the modules underneath call `current()`
  for themselves, so switching projects means switching the global; this names
  and bounds it.
- A root `README.md` for each of the seven examples. Each is now self-contained
  — its own config, sources, README and generated views — and the README is
  what the published section uses as its landing page.

### Changed

- The examples are **published**, at `examples/<name>/` on this project's site,
  instead of being excluded from it. 103 pages to 208. Each keeps its own
  title, theme derivation and record lines, because each was staged by the
  config that knows about it.

### Added

- `examples/constitution/docs/constitution.md` — the source document the
  example's record decomposes. The record asserted things *about* a
  constitution that was not in the repository, so nothing could check the
  decomposition. It lives under `docs/` so `doc_files()` scans it and its
  references are held to the same rules as any other prose.
- Nine documents covering source passages the record did not account for:
  `VALUE-005` (an error that lands on a person is not symmetric with one that
  lands on the work), `VALUE-006` (every sentence the reader must process is a
  cost charged to them), `VALUE-007` (a refusal from the person you are working
  for is information, not an obstacle), `PRACTICE-005`–`PRACTICE-009`, and
  `BOUNDARY-003` (never infer a person's pronouns from their name).
  `BOUNDARY-003` overrides two practices that would have licensed the
  inference, which is the example's clearest demonstration of precedence as a
  checked edge.
- `test_every_active_document_accounts_for_something_in_the_source` — the
  schema checks `PRACTICE → VALUE`; nothing checked `document → the text it was
  drawn from`, and that is the direction a record drifts in. Retired documents
  are exempt.

### Changed

- `BOUNDARY-002` to v2. As written it said restatement *instead of*
  reproduction, which read as a rule against quoting a source at all. Narrowed:
  reproducing is fine, but a copy must not stand in for the analysis and a
  reproduction must stay one — which is why the source page's references sit in
  annotation blocks after each section rather than as links threaded into
  quoted prose.

### Added

- `examples/constitution/` — a worked record with no code in it: an AI
  assistant's operating instructions decomposed into `VALUE`, `PRACTICE` and
  `BOUNDARY` schemes, where precedence is a **checked reference**
  (`BOUNDARY.overrides → PRACTICE`) rather than escalating emphasis, `grounds`
  is a typed reference so no rule stands on its own authority, and a practice
  is retired by a boundary from a different scheme.
- `test_every_example_stages_its_own_site` — every example is staged as its own
  Quartz vault and asserted to publish pages with nothing unplaceable and
  nothing redirected out to the repository. The root `luria.toml` excludes
  `examples/**` from *this* site because a parent config cannot stage a child's
  record, not because the examples are unpublishable; the test says which.

### Fixed

- **`luria index` was not idempotent** for any record whose vocabulary pages
  cite a retired document. `Config.is_generated` covered a scheme's index and
  tag pages but not its **vocabulary** pages, while `adr_index.view_dirs()`
  did — so the reference machinery (`doc_refs.doc_files` →
  `ref_status.scanned_files`, both filtered on `is_generated`) read a generated
  page as prose. The reports render in the same parallel pass that writes those
  pages, so the report saw the *previous* run's copy and a second index produced
  a different report than the first. A citation inside one also could not be
  excused: an `inactive-ok:` written into a generated file is erased by the next
  build. Present since vocabularies shipped; only a *retired* vocabulary member
  makes it visible.
- `tests/test_examples.py::lint_errors` ran six of `lint.run`'s nine checks, so
  an example could pass these tests and fail the real command. It now runs all
  nine — `check_status_vocabulary`, `check_contracts` and
  `check_version_history` were the gap, and `check_contracts` is what makes a
  typed reference a finding rather than a sentence.

### Documentation

- `examples/README.md` records two things staging made visible that `luria
  lint` cannot see: a `render = "document"` scheme's sources are cited by their
  **anchor in the assembled view**, never by filename — the file exists and
  lints clean but is never published — and a document scheme's stub must
  contain `{principles}`, without which every member's body is dropped while
  index and lint both stay green.

### Changed

- The Pages workflow builds after the generation job has committed the
  views on the default branch (`workflow_run` on the CI workflow), instead
  of on the push — which had deployed the merge commit, one bot commit
  behind — and builds nothing on a pull request, where a branch carries no
  views of its own. The scaffold's `pages.yml` has the same shape.

### Changed

- `luria lint` reads sources only. Whether a committed view is current is
  `luria index --check`'s question, asked in the generation job on the
  default branch; the lint keeps the view-directory rule (a hand-written
  file inside one is a violation), computed without writing anything. A
  branch is linted as it is, in CI and locally — nobody regenerates a view
  to check a record.
- The generate action's pull-request shape is repairs only: `views: "false"`
  (was `commit-views`) pushes the repairs and writes no view; the lint
  follows in the same job. The scaffold's workflow uses it.

### Changed

- A temporary code cited from a workflow file is the `workflow-temp-codes`
  warning class, on the enforcement dial, rather than a lint error: the
  generation job cannot push the rewrite on the workflow's own token, and
  can on a token with workflow write. This repository and the scaffold
  name the class in `fail_on`.

### Added

- `luria lint` reports a temporary code cited in a workflow file: the
  generation job rewrites it when the decision is numbered, and the
  workflow token may not modify `.github/workflows/`, so the job's push is
  refused. Cite the number once the decision has one, or say it in prose.

### Added

- `luria repair` writes every mechanical source repair — bare codes linked,
  a journal entry's missing `created:` filled from its path, a retired
  configuration reference removed — each a state the lint reports with this
  command as its remedy. Idempotent.

### Changed

- `luria index` writes views only; the source repairs it used to make first
  are `luria repair`'s.
- Generated views are committed on the default branch only, and source
  repairs on the branch that authored them. A pull request pushes its
  repairs onto the branch, regenerates the views in the working tree, lints
  the result in the same job, and commits no view — so branches never
  conflict on the decision index or the devlog book, and the review reads
  repaired sources. The generate action takes `commit-views: "false"` for
  that shape and a `repair-message`; the scaffold's workflow uses it.

### Added

- `[luria.schemes.X.field_groups.NAME]`: several fields of which an entry
  must carry some — `fields = ["arxiv", "doi", "url"]` with `require =
  "at-least-one"` (or `exactly-one`, `at-most-one`). The finding names the
  need and every field that would have met it; the record page lists the
  group ([#141](https://github.com/dmarx/luria/issues/141)).

### Changed

- The knowledge-base example requires *a source* of a paper — arXiv, DOI
  or URL — rather than an arXiv identifier, and gains a technical report
  with only a URL.

### Changed

- The status note is its own field: `status: Superseded` with
  `status_note: …`, where one scalar carried both. `status_note` is prose
  — a code in it is a citation the fixer links. A note still riding in
  `status:` is a lint finding, and `luria repair` moves it ([#141](https://github.com/dmarx/luria/issues/141)).
- `superseded_by:` is a reference field on every scheme: the successor a
  superseded document names, one code or a list, checked and resolved,
  rendered as `Superseded — by X` and as a *Supersedes* backlink. A
  `Superseded` document that leaves it empty is a lint finding. `luria
  index` fills it from an old-form `by CODE` note.

### Fixed

- `luria new adr --tags record,mechanism` crashed: Fire hands a
  comma-separated flag to the scaffolder as a tuple, and it expected a
  string. Both spellings now work.

### Added

- A frontmatter field backed by a scheme-local controlled vocabulary
  ([#141](https://github.com/dmarx/luria/issues/141)): `[luria.schemes.X.fields.NAME]` with `vocabulary`, `many`, `required` and
  `default`, the values in `NAME.yaml` beside the records shaped like
  `tags.yaml`. Closed — a value the file does not name is a finding. A
  default is read as the field's value wherever it is absent and is never
  written into the source. `luria index` renders a page per value beside
  the tag pages, the scheme's index links them, the record page lists the
  field with what absence means, and the site's record line shows the
  written values. A `world-bible` worked example.

### Added

- `many = true` on a declared reference: the field holds a list of codes,
  every element is checked and resolved, and each becomes an edge ([#141](https://github.com/dmarx/luria/issues/141)).

### Fixed

- A reference field given a YAML list was stringified, its first code
  checked and the rest silently ignored. A list where one code was
  declared is now a finding that names `many = true` as the remedy.

### Changed

- A contract finding cites the key that declared the obligation — every
  key when a field is in both `requires` and `references`, and the
  vocabulary file a derived tag group reads its members from ([#141](https://github.com/dmarx/luria/issues/141)).
- `docs/record.md` gains *What an entry must carry*: each scheme's
  obligations with where each was declared, from the same renderer the
  findings cite. Says so truthfully when there are none.
- The knowledge-base example declares `source` a `LIT` reference rather
  than a bare `requires`, as [#141](https://github.com/dmarx/luria/issues/141)'s second dogfooding experiment asked.

### Added

- Typed edges, read from what the record already says (`luria/edges.py`,
  [#141](https://github.com/dmarx/luria/issues/141)): a `Superseded — by` note, an `influenced_by:` list and any declared
  reference field are edges named for the relation. `luria site` renders each
  document's edges both ways on its record line — *Supersedes*, *Influenced*,
  *Source*, *Cited as `source` by* — where the site previously showed only
  that a page was mentioned.

### Changed

- `requires`, `references` and `tag_groups` are checked in one pass over a
  contract compiled per scheme (`luria/contract.py`, [#141](https://github.com/dmarx/luria/issues/141)), where each was
  its own loop over the record. Findings are unchanged; a field named in
  both `requires` and `references` is now reported once rather than twice.

## 2026-08-31

### Changed

- `luria migrate` now carries pinned endorsements through a scheme rename
  ([#135](https://github.com/dmarx/luria/issues/135), [ADR-066](record/decisions.d/ADR-066.md) v2): for each remote claimed via `remotes = [...]`, a pin
  is re-keyed to the new spelling with both hashes intact — the endorsement
  is of content, which a rename does not change, and prune-and-re-endorse
  would have silently vouched for unreviewed upstream drift. The claimed
  remote's discovered filename map is dropped for re-discovery instead (its
  keys and values both spell the old world); `luria remotes --refresh`
  rebuilds it, and upstream's own rename later surfaces as ordinary
  `remote-drift` for review.

### Added

- `luria remotes --pin [CODE]` endorses remote content by hash ([#135](https://github.com/dmarx/luria/issues/135)): the
  hash of each pinned document's bytes is committed to `remotes.lock.json`,
  `--refresh` records what upstream serves now, and `luria lint` reports
  every pinned document that changed since its endorsement — the new
  `remote-drift` warning class, promotable via `fail_on`. Re-endorsing after
  review clears the finding; a bare `--pin` endorses everything cited and
  prunes pins nothing cites any more ([ADR-066](record/decisions.d/ADR-066.md)).
- A `pin_url` template on a remote (or remote scheme) declares where its
  *stable bytes* live, so content behind a rendered page becomes pinnable —
  `pin_url = "https://arxiv.org/e-print/{1}.{2}"` pins the paper an abstract
  page fronts. Declared rather than guessed: only the project can vouch that
  a URL is content-stable.
- Arbitrary URLs can be pinned too: flag one where it is cited
  (`<!-- pin: https://… — why it matters -->`) and run `luria remotes
  --pin`. The flag is the registration — deleting it retires the pin, so a
  pin that fires too often costs one removed comment.
- `pin = true` on a remote (or one of its schemes) registers a whole code
  family: every cited reference is pinned by a bare `luria remotes --pin`,
  and the lint reports any not yet endorsed. A bare `--pin` syncs the
  lockfile to what is registered — config declarations, `pin:` flags,
  existing pins — and never re-endorses drifted content: that always takes
  the explicit `--pin CODE`, so a scheduled sweep cannot quietly launder a
  drift finding. This repo registers its own cited `LU-ADR` references.

### Fixed

- `luria remotes --refresh` no longer writes an authoritative empty map for a
  remote it could not read: a private repository's failed discovery used to
  flip every one of that remote's references to "absent from the remote".
  Failure now leaves the remote off the lockfile — or keeps the map it
  already had — so it stays on the code-only convention.
- The migration sweep (`luria migrate`) skips `remotes.lock.json`: its JSON
  nests a remote's prefix away from its tails, so the composed-span mask
  could not tell a foreign pin key from a local code, and a scheme rename
  would have rewritten another project's namespace. Machine-derived state
  is re-derived after a migration, never re-spelled.

## 2026-08-25

### Added

- A design principle: **exempting a ledger from one matcher exempts it from
  none of the others.** A mechanism that rewrites instances of a pattern
  records what it rewrote, in the pattern's own spelling — so every matcher
  for that pattern also matches its own ledger, and the exemptions do not
  transfer between them.

### Added

- `uniform_ok` on a scheme: the acknowledgement `inert-status` never had.
  Every other judgment call in luria can be answered where it is raised, but
  that finding is about a *scheme* and a scheme has no line to comment on, so
  a project whose uniformity was deliberate had no move. Set it — a mandatory
  reason — and the scheme leaves `inert-status` for a new
  `acknowledged-uniformity` section that still reports the count and status
  and appends the reason. It lapses on its own when a second status appears,
  and it cannot be promoted to a failure.

### Changed

- [ADR-057](record/decisions.d/ADR-057.md) is `Active` at version 2, having absorbed the acknowledgement. The
  check and the reply to it are one decision restated, not two.

### Added

- A design principle: **meet the project where it is.** A project picks its
  language, platform, forge and shape for reasons that have nothing to do with
  keeping a record; the record arrives afterwards and should fit what it
  finds. Held by being explicit in what the tool writes and forgiving in what
  it assumes — and by asking what has been assumed and never written down,
  since coupling to an environment rarely arrives as a decision.

- A decision on how principles are worded: **write one as a value unless it
  is actually a rule.** The test is whether it can be partly met. If it can,
  the aspirational voice keeps the state a value spends most of its life in;
  if the only outcomes are satisfied and violated, it is a rule and should
  read like one. Two of the fourteen principles here are rules and keep their
  voice. The question is now in the principle template.

### Fixed

- Every file the package reads or writes now names UTF-8 explicitly. Nothing
  did before, so each one took the platform's preferred encoding — cp1252 on
  a default Windows install, where `luria index` crashed writing a check mark
  into a status report, and a tree written that way was then unreadable to
  the same tool under `PYTHONUTF8=1`. Reproducible without Windows under
  `LC_ALL=C`, which is how it is now tested.
- The CLI reconfigures its output streams with `errors="replace"`, so a
  terminal that cannot encode the arrow in `luria init → path` prints `?`
  rather than a traceback. The console keeps its own encoding; only files are
  unconditionally UTF-8.

### Changed

- The README leads with the mechanism firing. A page cites a decision, the
  decision is superseded, and `luria lint` names the page nobody edited —
  before any vocabulary is introduced. Install and the sixty-second
  walkthrough follow; the families and the "ADR is not in the code" reveal
  move after them.
- The quickstart ends by breaking something on purpose: supersede a decision,
  see the finding land, then close it by fixing the citation or acknowledging
  it. `concepts.md` had promised this and the quickstart had never delivered
  it — a self-checking system whose tutorial never catches anything.
- `luria init --dry-run` is in the first-run path, and `CLAUDE.md` gets a
  sentence saying what it is and that nothing depends on it.
- The live record at dmarx.github.io/luria is linked from the README and
  declared as `Documentation` in the package metadata.
- `adopting.md` opens with what makes a record worth keeping, what happens if
  statuses never move, what should stay ordinary prose, how much machinery
  adoption adds, what is GitHub-specific, and what is least settled.

- `CITATION.cff`, which GitHub reads for its "Cite this repository" button,
  and a BibTeX block at the bottom of the README **derived from it** by
  `luria index` — a new generated region alongside the badges, checked for
  staleness by `luria lint`. Two hand-written copies of a citation is the
  drift [DP-3](record/principles.d/DP-003.md) names, and a citation is a bad thing to have two versions of:
  the wrong one is the one that reaches somebody's bibliography.

  No version in either. The version comes from the release tag, and writing
  one into a file by hand is the copy [ADR-053](record/decisions.d/ADR-053.md) removed.

### Fixed

- The ontology said every entry has a name, a standing and declared rules.
  Journals and fragments have none of those — a journal entry is identified by
  when it was written and carries no status at all. `status` and citation
  semantics now belong to **referable documents**, and the other families are
  described as what they are.
- "What people read cannot drift from what people file" claimed more than the
  tool delivers. Hand-written prose drifts; what cannot is a generated view
  from its sources. Scoped accordingly.
- Two documents disagreed about how many worked configurations ship — one said
  four, one said five, and the fifth had been added a day earlier. Neither
  states a count now.
- The README enumerated four statuses of the five in the closed vocabulary.
- The prior-art section named Doyle, de Kleer, AGM and Dung without
  references; they have DOIs now.

### Fixed

- `tests/test_prose_frontmatter.py` writes an `ADR-007.md` into a temporary
  project as fixture data, and the number collides with this repository's own
  [ADR-007](record/decisions.d/ADR-007.md), which is `Superseded` — so the scanner read five lines of fixture
  data as citations of a retired decision. Acknowledged at file level with
  what they actually are.

  The reference-status report now reads clean in every section: nothing
  cited unacknowledged, every code resolving, no stale annotations.

### Added

- `luria config` writes the `luria.toml` that `luria init` would have
  written, and stops. The shorthand covers the two things projects usually
  vary; anything else — a directory name, a narrowed status vocabulary, a tag
  group — is an edit to the config, and making that edit *after* a scaffold
  means moving directories the first run already created. Writing the config
  first and scaffolding second avoids the migration. `--stdout` prints
  instead, and works where a config already exists.

### Documentation

- `render = "index"` versus `render = "document"` is explained rather than
  named. `modeling.md` gains the choice — one question about how the set is
  read, with the two checks worth testing an answer against — and
  `project-memory.md` gains a table of what each actually produces, including
  that `output` means a directory in one and a file in the other.

### Added

- `luria init` infers `issue_url` from the `origin` remote when one is not
  given, for hosts whose issue path is known (GitHub, GitLab), and reports
  what it used. The value cascades — `[luria.site]` derives its title, Pages
  URL and source base from it — so a repository with a remote scaffolds a
  correct record with no configuration at all.

### Added

- `luria init --schemes` and `--journals`, for a project that wants the
  shipped defaults plus a family or two:

  ```console
  $ luria init --schemes "RFC,SPEC:document" --journals "incidents:day"
  ```

  Each entry is `NAME` or `NAME:kind`, and the paths follow the prefix. The
  shorthand is an argument rather than a stored format — what lands in
  `luria.toml` is the ordinary commented table, so nothing reads it back and
  the config looks like every other project's.

### Added

- `docs/concepts.md`, between the quickstart and the modeling guide: the
  shortest complete account of the model — entries, citations, the status
  field everything hangs off, what a finding is and how one is answered, and
  the prior art the mechanism comes from. The page existed before the docs
  rewrite and was dropped; the rewrite left a gap between "do the loop" and
  "choose between the options", which this fills.

### Changed

- [ADR-058](record/decisions.d/ADR-058.md)'s rejection note no longer rests on the concepts page not existing,
  since it does. The reason that survives is the one that mattered: the README
  opens on what the record does rather than on what to call it.

### Fixed

- The README carried two badge blocks. The generator updates the first, so
  the second had frozen at numbers three weeks stale. It was left behind when
  the pitch rewrite inserted a new block above it.

### Changed

- The section introducing the four families is `## Kinds of record` rather
  than `## It is not only for decisions`, which argued against an impression
  the reader has no way to have formed.

### Added

- A scheme may name where its tag vocabulary lives — `tags = "record/topics.yaml"` —
  so two schemes can share one file instead of keeping a copy each.
- A tag may declare `primary_for: [LIT, SOTA]`, and a `tag_groups` entry that
  lists no tags derives its membership from those keys. One vocabulary file
  can now give two schemes different primaries without repeating the shared
  part.
- `[luria.schemes.X.references]` declares that a frontmatter field holds a
  code from a named scheme. Where `requires` checked only that a field was
  truthy, a declared reference checks that it is present, is a code, belongs
  to that scheme, and resolves.

### Changed

- A scheme's `_template.md` is no longer scanned for code references. It is a
  form the tool reads, not an entry in the record, so its example codes were
  reported as citations — a template with a realistic example produced a
  finding against itself. Link targets in templates are still checked.

### Fixed

- Nothing yet broken by this; all three additions are inert until declared.

### Changed

- Nine proposals adopted: [ADR-041](record/decisions.d/ADR-041.md), [ADR-052](record/decisions.d/ADR-052.md), [ADR-053](record/decisions.d/ADR-053.md), [ADR-054](record/decisions.d/ADR-054.md), [ADR-055](record/decisions.d/ADR-055.md),
  [ADR-056](record/decisions.d/ADR-056.md), [ADR-060](record/decisions.d/ADR-060.md), [ADR-061](record/decisions.d/ADR-061.md) and [DP-010](record/principles.d/DP-010.md). Each describes something the tree
  already does; leaving them `Proposed` said the question was open when it
  had been settled in code.
- [ADR-058](record/decisions.d/ADR-058.md), which asked the README to call luria a truth maintenance system,
  is `Rejected`. The README rewrite says what the record does in its own
  terms, and the concepts page the decision also named no longer exists.

### Documentation

- A decision recording why the skip-marker checker was dropped: it cannot
  fire when the marker is on a tip that stays the tip, which is the case that
  does harm, and does fire on commits that suppressed nothing. Required
  status checks in branch protection are the answer, and are not something
  this package can ship.

### Changed

- Test fixtures that model a principles scheme now use a `VP` prefix over
  `docs/values.md` rather than borrowing `DP`. A rename of the real scheme
  would have swept them: `luria migrate` walks tracked source files on the
  grounds that "a source file answers as truthfully as a document does", and
  a fixture's codes are not claims about this record. Six test files, and the
  `UP` remote's document-scheme fixtures with them.

### Fixed

- Five demonstration codes carried no acknowledgement, so they sat in the
  unresolved-codes report indistinguishable from typos: `DP-017` in
  `migrate.py`, `ADR-123` in `concretize.py` and again in [ADR-049](record/decisions.d/ADR-049.md)'s worked
  collision example, `DP-018` in [ADR-040](record/decisions.d/ADR-040.md), and the `[ADR-0` string literal in
  `test_concretize.py` that the scanner reads as a code. Each file now
  carries an `unresolved-ok-file:` directive next to the reason. The report
  reads "every code resolves" for the first time.

### Added

- `docs/modeling.md` — designing a record: what belongs in one, which family
  fits which material, the rule for when two kinds of entry are two schemes,
  what the schema can be made to refuse, and five worked shapes.
- `docs/importing.md` — turning material that already exists as data into a
  record, and what that transform surfaces.
- `examples/knowledge-base/` — a record of domain content rather than project
  meta-documentation: two schemes citing each other with separate statuses,
  required fields, and a one-primary-category rule. Built and linted by CI
  like the others.

### Changed

- The README leads with what a record *is* — entries with a name, a standing,
  declared rules and generated views — rather than with the furniture it
  ships with or the file format it happens to use. Markdown is demoted to an
  implementation note explaining why plain files are chosen (participation)
  and saying plainly that nothing in the model depends on them.
- The README names four shapes a record can take.
- `project-memory.md` gains a **Constraints** section. `requires`,
  `tag_groups`, `titles_generalize` and `inert-status` previously appeared in
  the prose docs only as names in the lint contract.
- A register pass over `modeling.md` and `project-memory.md`: headers now
  label their contents rather than stating verdicts or withholding them,
  padded triads are cut to the number of things there actually are, and a
  few staged constructions state their finding instead. Em-dash density is
  left alone — this project's own prose runs 2.5 to 3.5 per 150 words, and
  scrubbing that would make the docs less like the record they document.
- `adopting.md` documents two CI hazards: another workflow committing to the
  branch defeats the generate/lint handoff from outside, and a commit message
  containing the skip marker suppresses its own run.

### Changed

- The hand-written documentation — README, CLAUDE.md, CONTRIBUTING, and
  every prose page under `docs/` — was rewritten from scratch against a
  deliberately stripped checkout, reorganized around five pages:
  quickstart, project-memory, cli, directives, and adopting.

### Removed

- The docs pages `api.md`, `schemes.md`, and `in-practice.md`; their
  subject matter is folded into the rewritten set.

## 2026-08-24

### Added

- **`docs/record.md` — what *this* project's record is made of**, generated by
  `luria index` from the loaded `luria.toml`: the schemes it named and the
  shape of their codes, where journal entries are filed and where the books
  render, the fragment directories, the remotes it can cite, the `luria new`
  command for every kind, and the settings it moved off the defaults. The
  filing table comes from `new.kinds()` — the CLI's own dispatch mapping — so
  it cannot advertise a kind `luria new` would reject ([ADR-059](record/decisions.d/ADR-059.md)).

### Changed

- **`docs/configuration.md` now renders only in Luria's own tree.** The
  reference is generated so it cannot drift from `luria/config.py`, and that
  argument only holds where `config.py` is a file the reader can open.
  Downstream it was a vendored copy of Luria's schema, stamped *edit
  `luria/config.py`, not this file* at a reader with no such file, going stale
  on their next upgrade with nothing in their repository responsible for it.
  `record.md` is what an adopting project gets instead, and links the schema
  rather than restating it.

### Upgrading

- The first `luria index` after this release **deletes** an orphaned
  `docs/configuration.md` and says so, guarded on the generator's own marker —
  a page at that path that Luria did not write is left exactly where it is.
- `luria lint` will then ask for a `record.md` row in your `docs/README.md`.
  That is a judgement call (you describe your own page), which is why it is
  asked for rather than guessed at.
- Any prose that linked the old page needs repointing — at `record.md` for
  "how our record works", or at
  <https://github.com/dmarx/luria/blob/main/docs/configuration.md> for the
  schema.

## 2026-08-17

### Added

- An optional `statuses.yaml` in a scheme's directory, beside `tags.yaml` and
  shaped like it: which of [ADR-003](record/decisions.d/ADR-003.md)'s five statuses the scheme uses, and what
  each one means there. A record whose status the scheme does not declare fails
  the lint, and the meanings render above the index table they explain.
- `check_status_vocabulary`: a `statuses.yaml` key outside the closed five is
  an error. Narrowing the vocabulary per scheme is the point; extending it is
  what [ADR-003](record/decisions.d/ADR-003.md) bought and this does not sell it back.

### Documentation

- `docs/configuration.md` and `docs/adopting.md` describe the file, including
  the part that is easy to get backwards — the words stay closed, only their
  meanings and their per-scheme subset are yours.

### Added

- `broken-targets`: every relative markdown link target in record prose is
  resolved from where that prose *renders* — `link_base`, the same authority
  `luria link --fix` uses to write one — and reported when it does not exist.
  A warning by default, nameable in `[luria.lint] fail_on`.
- `target-ok:` acknowledges a target that deliberately resolves to nothing,
  such as a link into a build output that CI writes but does not commit. The
  first directive whose argument is a path rather than a code.

### Fixed

- The scaffolded decisions stub shipped two links that are dead in every
  project `luria init` creates: `[_template.md](_template.md)` and
  `[design-principles.md](../design-principles.md)`, both written relative to
  the stub's own directory rather than to `docs/decisions/`, where it renders.
- The scaffolded decision template wrote its supersession example as a link,
  `[ADR-NNN](ADR-NNN.md)`, so a placeholder read as a citation to a file nobody
  has. It is a code span now, matching the placeholder on the next line.

### Documentation

- `docs/directives.md` gains a `target-ok` section, and says why this one is
  about the path rather than the code every other directive governs.

### Added

- `inert-status`: a scheme where every record shares one status is reported.
  `active` is what `retired-citations` reads, so nothing is ever retired there
  and the citation checks cannot fire — the build is green because nothing is
  being judged rather than because nothing is wrong. A warning by default,
  nameable in `fail_on`. Exempt below ten records, for a `render = "document"`
  scheme, and for a scheme that declares exactly one status on purpose.

### Fixed

- **The published version and the git tag can no longer disagree.** 0.4.0 was
  tagged and released against a tree whose `pyproject.toml` still said
  `0.3.0`, so `python -m build` produced a *0.3.0* wheel and PyPI rejected it
  as a duplicate — after the GitHub release was already published, and with
  `twine check` and the cold-install smoke test both passing, because neither
  validates identity. `pyproject.toml` is bumped to 0.4.0, and the build job
  now asserts the built wheel's version equals the release tag (`v` prefix
  tolerated) before the publish job ever runs. The version was a
  hand-maintained projection of a source of truth kept in two places, which is
  what [DP-5](record/principles.d/DP-005.md) predicts will drift; this is its
  rung-2 remedy — guard the property. Rung 1, deriving the version from the
  tag with `hatch-vcs`, is the better fix and needs `fetch-depth: 0` on the
  publish checkout, so it is left as a follow-up rather than bundled into a
  release-unblocking change.

### Fixed

- **`move_doc` lands a document under a temporary code, not a number.** "The
  next free number" is no more a fact inside a migration than it is on a
  branch: every operation plans against the tree as it is *now*, so two moves
  into one scheme both read the same highest number, and the second `git mv`
  silently overwrote the first. The move now mints a temp code
  ([ADR-049](record/decisions.d/ADR-049.md)) and `luria concretize` assigns the
  real number afterwards, at the serialization point — the same bargain
  `luria new` already makes, rather than a second allocator with its own
  arithmetic. The document ends up carrying both aliases: the code it migrated
  from, and the provisional one it wore in between.

- **`luria concretize` rewrites the anchor spelling too.** Its sweep was a
  case-sensitive replace, so it upgraded `ADR-tmp47fje` but walked straight
  past `#adr-tmp47fje` — leaving a live link pointing at a heading that no
  longer existed. Generated views are re-derived and were never at risk; a
  hand-written or migration-written link was.

- **`Pair` no longer returns a tail typed `int | str`.** The padded-number
  spelling and the opaque temporary identity are not the same kind of value,
  and collapsing them pushed the ambiguity out to every call site, which then
  had to test the type to learn which it had. Replaced with `old_parts`,
  `new_parts`, `new_is_provisional` and `new_anchor_tail`, so the padding
  question and the provisional question are asked separately — they are
  separate questions. A test now pins that a rename mirrors each citation's
  own spelling: `DP-004` stays padded, `DP-4` stays bare, the anchor stays
  bare.

### Fixed

- **`luria migrate`'s relink pass now stops where the hyperlink lint stops**
  ([#90](https://github.com/dmarx/luria/issues/90)). It walked every tracked
  file and linkified what it found there, while `luria link --fix` walks
  `doc_files()` — the fixer running wider than the linter checks, which is the
  disagreement `doc_refs` exists to prevent. The first real `move_doc`
  migration turned two moved documents into a 499-file working tree, 469 of
  them exactly `HEAD` plus markdown links written into Python comments,
  TypeScript comments and workflow YAML. The *sweep* still walks every tracked
  file, and should: "does this text spell a code that moved?" is a question a
  `.py` comment answers as truthfully as a document does. Only the linking half
  was scoped wrong.
- **A worded citation in a source file follows the move too.**
  [#89](https://github.com/dmarx/luria/pull/89) caught the prose-labelled form
  by the *address* it points at — which works in a document, where the citation
  is a link, and misses it entirely in code, where `(design-principles #17)` is
  normally unlinked: no code for the code swap, no address for the address
  swap. Eight of them survived the strata-g promotion, naming a document that
  had moved. The sweep now respells them using `find_refs`, the same recognizer
  that would have turned the phrase into a link in the first place, so the two
  cannot disagree about what counts as a reference.
- **A `formerly:` stamp is no longer reported as a dangling reference.** The
  reference scan is deliberately unmasked, so it read the alias the move had
  just written and reported `DP-017 resolves to no document` against the file
  the migration had created — one warning per moved document, every time, for
  the one construct whose entire purpose is to name a code that resolves to
  nothing. `sweep_text` already excluded `formerly:` blocks for the mirror
  reason (a later migration must not rewrite an earlier one's trail); the two
  exclusions now share `doc_refs.FORMERLY_RE`, because they are one exclusion.

### Fixed

- Every warning class `status_sections` can emit is now nameable in
  `[luria.lint] fail_on`, and a test asserts it over the whole vocabulary
  rather than one class. `legacy-spellings` had been emitted since rung one
  landed but was missing from `FAILABLE`, so a project asking to enforce it was
  told *"which is no warning class"* — the dial rejecting a notch it was
  already printing on, which is
  [DP-1](record/principles.d/DP-001.md) inside the guard written to catch
  exactly that. The tuple entry itself rode in unremarked with the
  `narrow-titles` work; this is the test that would have caught the omission,
  and the changelog line it never got.

### Fixed

- **A generated view the project gitignores is no longer reported stale.** A
  project can point `[luria.paths] reports` at a build directory and publish
  the result as a CI artifact instead of committing it. A fresh clone then
  never has the file, so *missing* read as *stale* — and the remedy the
  failure printed, "regenerate and commit the result", is the one thing
  `.gitignore` forbids. Downstream that meant a docs job red on every commit
  for a day, on a check nothing could satisfy, which is
  [DP-1](record/principles.d/DP-001.md) wearing a green hat: the tool refused
  and its explanation was impossible to act on. `--check` now excludes
  gitignored outputs from all three staleness kinds. Writing is unchanged —
  `luria index` still renders an ignored view, because *not committed* is not
  *not wanted*; that report is exactly what the artifact upload publishes.
- **`luria lint` and `luria index --check` share one staleness rule set.** They
  each had their own copy of the same three rules — stale view, orphan in a
  view directory, drifted README badges — and the fix above landed in one of
  them, so `lint` went on rejecting the identical tree the generator had just
  called current. That is the fixer/linter split this package exists to
  prevent, reproduced inside the package. `adr_index.staleness()` is now the
  single answer both consume; only the wording stayed with the linter, because
  a build log and a `--check` want different sentences. A test pins the
  invariant from outside: whatever one command says about a tree, the other
  says too.

### Fixed

- `luria migrate`'s `move_doc` no longer leaves links pointing at a moved
  document's old address. A move always crosses schemes, and a scheme's
  address is more than its code — a same-render move changes the directory, a
  cross-render move changes the whole shape (`page.md#anchor` ↔ `dir/CODE.md`).
  Swapping the code inside the old link fixed the label and left the target
  pointing at a file that does not exist, silently, with the lint clean.

  Citations of a moved document are now found by the ADDRESS they point at
  rather than by their label, replaced with the new code, and linked by the
  fixer from the resolver — the one place that knows how each scheme is
  addressed. A worded citation is rewritten too, label and all: keeping the
  label resurrects the problem, because the `#17` left behind is itself a
  reference the fixer re-links to the anchor the move just vacated.

### Added

- **`requires = [...]` on a scheme** — frontmatter fields it demands beyond the
  standard set. This is what makes a cross-scheme `luria migrate` move safe to
  automate ([ADR-040](record/decisions.d/ADR-040.md)): a document moved into a
  scheme whose template asks for fields the source never had cannot have them
  invented, so the move succeeds and the *lint* fails until a human supplies
  them. The machinery relocates a document; only a person vouches that it
  belongs.

### Changed

- **`origin:` is prose, like `summary:`** — references written there are linked
  by `luria link --fix` and checked by the lint. It was already *rendered* as
  markdown into a principle's metadata line, so a hand-written link displayed
  correctly while nothing maintained it: the worst of both, and a rot with no
  alarm. The reference machinery now reads a `PROSE_KEYS` set instead of naming
  `summary` in four places, and the membership rule is stated — a key is prose
  exactly when the generator renders its value as markdown. Deliberately not
  configurable: a project cannot make a field prose by declaring it so.

### Added

- **`luria migrate`** — execute a migration spec from `record/migrations.d/`,
  renaming a scheme or moving documents between schemes without losing the
  record's memory ([ADR-040](record/decisions.d/ADR-040.md), now Active). Two
  operations:
  - `rename_scheme` rewrites a whole code family, following the scheme's view,
    the remotes that mirror this project, and any extra config files named in
    the spec.
  - `move_doc` relocates one document to another scheme, auto-numbered in the
    target. With `strategy = "supersede"` it *copies* instead: the source stays
    where it is, tombstoned as `Superseded — by <new code>`, and is deliberately
    left out of the rewrite mapping so existing citations keep resolving to the
    original. That is the shape a promotion wants — the old document is still a
    true record of what happened, and only its *output* moved.

  `--dry-run` prints the plan and changes nothing; `--commit` commits and
  appends the migration to `.git-blame-ignore-revs` so blame reads through it.
  The sweep is mapping-driven, never prefix-driven: only enumerated pairs are
  rewritten, foreign composed codes (`SG-DP-4`) are masked because another
  project's namespace is theirs, and the spec file itself is never swept —
  its mapping is written in old spellings on purpose.

- **`luria new migration`** scaffolds a numbered spec, because execution order
  is information: a move can depend on a rename.

- **`luria/aliases.py`** — the alias map that migrations resolve through,
  derived fresh from `formerly:` frontmatter rather than hand-kept. Complements
  the concretization-flavoured alias resolution already in `doc_refs`: that one
  answers for temporary codes, this one for any renamed code.

### Added

- **`narrow-titles`**, a warning class for a title that names one of the
  project's own concrete nouns in a scheme whose documents claim to transfer.
  A principle stated about the artifact it was first noticed on stays true,
  renders, and passes every other check — it simply stops being cited, and
  nothing could see that. Two config surfaces: `[luria.lint] narrow_terms` for
  the project's vocabulary, and `titles_generalize = true` per scheme for the
  opt-in. **Luria ships no vocabulary**, so an adopter who has not configured
  one sees nothing at all — the class is absent, not empty. A word used in
  another sense is acknowledged in-document with `broad-ok:`, through the same
  directive parser as `inactive-ok:`, rather than by shrinking the vocabulary
  and stopping it protecting every other document.

- A principle carried in from strata-g, luria's first consumer: **"It's not
  mine, but I'll pick it up anyway"** — fix the debt you encounter whether or
  not it belongs to the task you came for, bounded by *repair, don't redesign*
  and *say what you picked up*. Added to this record and to the `template/`
  starter set.

### Fixed

- The `DP` scheme now uses `allocate = "merge"`, which the decisions scheme has
  had since [ADR-049](record/decisions.d/ADR-049.md). Without it two concurrent
  branches each took "the next free principle number" and both got the same one
  — a collision that had already happened here. A scheme that renders as a
  document is no less prone to it than one that renders as an index.

### Added

- **[DP-010](record/principles.d/DP-010.md), "One decision, one thing."** A decision with two unrelated halves
  is one nobody can cite half of: the second half has no code, so nothing can
  point at it; superseding the first silently retires reasoning nobody meant to
  withdraw; and the alternatives section quietly covers whichever half the
  author found more interesting. The test is whether the two halves could have
  been decided differently.

  Earned on the second re-derivation, per the rule for adding one — three
  splits in a single session, each made for this reason and none of them by
  rule.

### Documentation

- Templates and the decisions stub now point at **`luria new <kind>`** instead
  of telling the reader to copy `_template.md` by hand. The copy instruction
  predates the command and had outlived it: `new`'s kinds are derived from
  config, so `luria new <kind>` works for a scheme the moment it is declared,
  and it assigns the identity — which hand-copying does not, and which is how
  two branches end up claiming one number. Which identity depends on the
  scheme's `allocate` mode, so the comment names the mechanism rather than one
  of its two outcomes: `filing` takes the next free number on the spot, `merge`
  mints a temporary code that `luria concretize` numbers where merges
  serialize. Fixed in both the shipped
  `template/` scaffold and this project's own record, so an adopter and a
  maintainer read the same instruction.

### Added

- **[ADR-058](record/decisions.d/ADR-058.md): luria is a truth maintenance system, and should say so.**
  Nobody could name the category, so every description reached for a new
  metaphor. The category exists and is from 1979. The documentation now leads
  with the mechanism — retract a premise, and the build names what rested on it
  — and gives TMS as the second sentence.
- `docs/concepts.md` — the model and its prior art.
- `docs/quickstart.md` — fifteen minutes ending in a real finding.
- `docs/schemes.md` — designing record families beyond decisions.
- `docs/cli.md` — every command, and the CI wiring including the version-split
  trap.
- `docs/api.md` — the Python surface, with stability marked.
- `docs/in-practice.md` — the three existing records compared: luria itself,
  strata-g, and a corpus project. What varied, what drove each choice, and
  the short list of things all three do the same way.
- `CONTRIBUTING.md`.

### Changed

- Every hand-written page rewritten from scratch: `README.md`,
  `docs/README.md`, `docs/adopting.md`, `docs/directives.md`,
  `docs/project-memory.md`. The README's four competing self-descriptions are
  replaced by one lead and one placement.

### Documentation

- An ADR (*Proposed*) for **the draft signal**: a draft pull request carrying a
  `Proposed` decision means the contribution itself is the question — the choice
  could only be weighed from the finished diff, the writeup argues the trade in
  both directions, and rejection is a live, cheap outcome. Merge flips the
  decision `Active`, close files it `Rejected`, and either way the record keeps
  the reasoning. Use it when the work exists to settle its own worth; skip it
  for agreed work, where a draft only slows the loop.

### Changed

- **A declared family replaces the shipped default** ([ADR-047](record/decisions.d/ADR-047.md)). `schemes`,
  `fragments`, `journals` and `remotes` are now yours entirely the moment
  you declare them: a record of RFCs and specs has no phantom ADR scheme,
  and a declared scheme's omitted `output` is genuinely unset — the view
  renders beside its sources, as the docs always said it would. Settings
  tables (`paths`, `code`, `lint`, `site`) still merge per key.

**Upgrading:** a config that declared *part* of a family while relying on
the rest from the defaults — say `[luria.schemes.DP]` alone, expecting `ADR`
to persist — now owns the family it declared. Add the missing entries
explicitly; the shipped template always declared its families in full, so
records scaffolded by `luria init` are unaffected.

### Added

- **`luria init --config my.toml`** ([ADR-048](record/decisions.d/ADR-048.md)): write the `luria.toml` you
  want and init installs it and scaffolds exactly that shape — a directory,
  template and view stub per scheme, templates per journal and fragment
  directory, and a docs index listing the views your record actually
  renders. A project that already has a `luria.toml` now gets *its* shape
  scaffolded rather than the template's. `--config` against a project that
  already has one is a hard error, never a silent skip.

### Fixed

- An index-rendered scheme with no `README.stub` is titled after itself
  rather than `# Architecture decision records` — the same defect the
  document render had, fixed the same way.
- A fresh `luria init` → `luria index` → `luria lint` runs clean again: two
  bare references in the template (`LU-ADR-048` in the docs index prose,
  `DP-1` in the principles stub) became visible to the scheme-driven
  reference detection and would have made every new scaffold start red. The
  three-command adoption loop is now a CI-run test, so the class stays
  closed.

### Changed (review round)

- `luria new` stamps an unnamed fragment with its filing moment
  (`20260812-021035.md`), the identity the devlog already uses, instead of
  naming it after the git branch — which collided the first time a branch
  was restarted after a squash merge and refiled ([ADR-036](record/decisions.d/ADR-036.md), v2). `--name`
  remains the explicit override and still reopens rather than duplicates.
- Generated views are marked `linguist-generated` in `.gitattributes`, so
  PR review collapses them by default and a contribution's diff reads as
  its sources. The views stay committed; only review's rendering changes.

### Proposed

- [ADR-049](record/decisions.d/ADR-049.md): schemes gain an `allocate = "merge"` mode — `luria new` issues a
  temporary code (`ADR-tmp47fje`) that is first-class on its branch, and
  `luria concretize`, run where merges serialize, assigns real numbers in
  merge order and records the temporary code as a permanent `formerly:` alias.
  Filed from the review discussion on [#76](https://github.com/dmarx/luria/issues/76); implementation to follow in its
  own PR.

### Changed

- **The published version is derived from the release tag** rather than a
  hand-written `pyproject.toml` field, completing the fix [#93](https://github.com/dmarx/luria/issues/93) began: `hatch-vcs`
  reads `git describe`, and the publish checkout fetches tags so there is
  something to describe against. [#93](https://github.com/dmarx/luria/issues/93)'s assertion that the built version matches
  the tag stays — deriving prevents the drift, the guard makes a recurrence loud.

### Fixed

- **A scaffolded project no longer starts with dangling references.** Three
  illustrative codes in shipped templates came from the real sequence and
  resolved to nothing in a fresh scaffold (`ADR-049` in two `_template.md`
  files, `ADR-001` in `CLAUDE.md`); they now use the `FX-` fixture prefix.
  Three more in the scaffolded workflows cited Luria's own decisions bare, so
  they read as the adopting project's decisions — they now compose as `LU-`.
  A fresh `init` + `index` + `lint` went from 5 unresolved codes to none.

### Fixed

- **A tag page names its own scheme.** Pages for a non-ADR scheme were headed
  "ADRs tagged `x`" and counted "N of M decisions", regardless of what the
  scheme actually holds — the same wart `DEFAULT_STUB` already avoids for the
  index.
- **A tag blurb keeps its capitals.** `str.capitalize()` lowercases everything
  after the first character, so any blurb running past one sentence, or naming
  anything capitalised, was silently downcased.

### Added

- **`[luria.schemes.X.tag_groups]`** — a scheme can declare which of its tags
  combine, and `luria lint` enforces it. A group takes `tags`, an optional
  `require` (`any`, `at-most-one`, `exactly-one`), and an optional
  `excluded_by` naming tags that forbid the group. Opt-in per scheme, so a
  record declaring no group is unconstrained. `tags.yaml` has always said what
  a tag *means*; this says which may appear together, for vocabularies that are
  axes rather than piles.

### Added

- `luria index` now renders `docs/configuration.md`, a reference for every
  `luria.toml` key generated from the config dataclasses themselves — prose
  from their docstrings, key tables from `dataclasses.fields()`. A key that
  exists in the schema is a documented row whether or not anyone remembered
  to describe it ([ADR-044](record/decisions.d/ADR-044.md)).

### Documentation

- The docs say what Luria can be configured *into*, not only what it ships
  as. `docs/adopting.md` gains "Shaping the record to your project" — worked
  examples for a second document family, a second journal, collocated views,
  fragment styles, `uid` remotes for citing things that are not Luria records
  (arXiv identifiers, ticket keys), and the `fail_on` enforcement dial.
- The README and the scaffolded `CLAUDE.md` now say plainly that the four
  shipped subsystems are a default rather than the machinery's fixed parts,
  and point at the configuration reference.
- Both documents state a limit rather than leaving it to be discovered:
  adding a scheme costs one table, but renaming one is still a manual pass
  ([ADR-040](record/decisions.d/ADR-040.md)).

### Added (examples)

- `examples/` holds four complete, working projects — RFCs beside specs, a
  collocated layout, three journals at three granularities, and `uid` remotes
  citing arXiv papers, Jira tickets and CVEs. `tests/test_examples.py` builds
  each one and runs the real `luria index` and `luria lint` against it, so
  these are configurations CI defends rather than prose ([ADR-045](record/decisions.d/ADR-045.md)).

### Fixed

- A `render = "document"` scheme with no `README.stub` no longer emits the
  heading `# Design principles` regardless of its prefix. A SPEC family
  rendered as a document is titled after itself.
- `luria init`'s scaffolded `docs/README.md` now lists the configuration
  reference, so a freshly initialized project passes `luria lint` on the first
  run as the adoption guide promises. An existing project upgrading will see
  one docs-index violation naming the missing entry; adding the line clears
  it.
- Two wrong claims in the new adoption guidance, both caught by building the
  examples: `active` selects from the closed status vocabulary and cannot
  extend it, and omitting `output` does not collocate the shipped `ADR`
  scheme (set it equal to `dir`). Both are now documented accurately and
  pinned by tests.

### Fixed (reference checking)

- **Every configured scheme is now linted and linked, not just `ADR`.**
  Reference detection matched three hardcoded patterns, so a project with an
  `RFC` or `SPEC` scheme got indexes, tag pages and `luria new rfc` — and no
  reference checking at all. `RFC-7` in prose was neither linked nor reported
  ([ADR-046](record/decisions.d/ADR-046.md)).
- The bare `DP-6` spelling is found. `CLAUDE.md` and the scaffolded template
  both tell contributors to write the bare code and let `luria link --fix`
  spell the target; for design principles that had never been true, because
  only the prose spelling (`design principles #6`) was matched. Applying the
  fix linked 38 references in this repository that had accumulated unseen.
- Cross-scheme references resolve in both directions — a file link into an
  index-rendered scheme, an anchor into a document-rendered one, each from
  the base where the citing text renders.

**Upgrading:** references your record has been carrying unchecked will become
violations in one pass. Run `luria link --fix` and read a sample of the diff
rather than trusting it wholesale.

### Fixed

- **Two acknowledgements stopped applying when the sequence reached [ADR-053](record/decisions.d/ADR-053.md).**
  The specimen lists in `ADR-014` and `tests/test_adr_index.py` borrowed a code
  from the real sequence, and a real fifty-third decision made it resolve. This
  is the second time — `ADR-032` went the same way — so `ADR-014` now records
  that trimming the list is the symptom fix and the `FX-` prefix is the cause
  fix.

### Fixed

- **A generated scheme's index no longer renders stray `{` and `}`.** The
  `README.stub` scaffolded for every non-ADR scheme carried `{{categories}}` and
  `{{table}}` — the `str.format` escaping convention — while `init.py`
  substitutes with `str.replace`, so the doubled braces survived into the file
  and every generated index carried two literal braces. The hand-shipped
  decisions stub uses single braces and was always correct, which is why this
  only affected schemes `luria init` generated.

### Changed

- **This repository's own record now allocates at merge** ([ADR-049](record/decisions.d/ADR-049.md),
  adopted): `luria new adr` mints a temporary code on the branch, and the
  push-to-main docs job runs `luria concretize` — with `concretize --check`
  guarding the same run. The shared `actions/generate` composite gained a
  `concretize` input, gated to non-PR events, and the scaffolded template
  workflow passes it the same way, so an adopter flipping `allocate =
  "merge"` gets the serialization-point wiring free.

### Added

- **The `legacy-spellings` warning class** ([ADR-040](record/decisions.d/ADR-040.md), rung 1 complete): a
  citation still written in a concretized code's old temporary spelling is
  reported with its remedy — `path:line ADR-tmpxxxxx → ADR-123` — and
  promotable to a failure via `[luria.lint] fail_on`. `luria link --fix`
  upgrades the spelling to the canonical code rather than engraving the old
  name into a fresh link. The in-tree steady state is zero, so a row means
  an in-flight branch merged after a concretization pass. The `formerly:`
  field itself is excluded — it is the alias record, not a citation.

### Decided

- [ADR-044](record/decisions.d/ADR-044.md) through [ADR-049](record/decisions.d/ADR-049.md) — the configuration reference, executable
  examples, scheme-driven reference detection, family-replacement merge
  semantics, config-planned init, and merge allocation — are now Active.

### Changed

- The decision index gains a real Title column. The middle column was one
  blob — the summary when present, else the title — under a header that
  said "Title", so any document with a summary showed its summary
  mislabelled. Rows now read code | title | summary | status, and a
  document without a summary gets an honestly empty cell rather than its
  title twice.

### Added

- **Merge-allocated schemes** ([ADR-049](record/decisions.d/ADR-049.md)): `allocate = "merge"` makes
  `luria new` issue a temporary code (`ADR-tmp47fje` — a tail that can never
  be read as a number) instead of claiming the next number from a branch.
  Temporary documents are first-class: indexed, linted, citable bare or as
  a wikilink, cross-referencable before they have a number.
- **`luria concretize`**: run wherever merges serialize, it assigns real
  numbers in merge order (commit time, the ordering the changelog collector
  already trusts), renames the files, rewrites every reference — history
  included, journals and the collected changelog too, so exactly one
  spelling of each code exists in the tree afterwards — and records each
  temporary code in the document's `formerly:` frontmatter.
- **Permanent aliases**: a code listed under `formerly:` resolves forever,
  in both the bare and wikilink spellings — for the citations no rewrite
  can reach: PR threads, commit messages, other repositories, and branches
  cut before concretization, which merge clean and modernize on their next
  `luria link --fix`.
- **`luria concretize --check`**: the trunk's guard — exits 1 naming any
  temporary code, for CI on the default branch.

The default is unchanged: schemes without `allocate = "merge"` number at
filing exactly as before.

## 2026-08-10

### Added

- **Wikilinks** ([ADR-025](record/decisions.d/ADR-025.md),
  [#9](https://github.com/dmarx/luria/issues/9)): `[[ADR-013]]`,
  `[[SG-DP-18]]`, `[[ARXIV-2403.05530|a label]]` — typed references the
  author asserts, resolved against everything the machinery can construct
  (local scheme codes including the bare `DP-3` spelling, document-scheme
  anchors, remote and uid-remote codes, issue numbers with no cue needed).
  `luria link --fix` consumes them into plain markdown links; an
  unresolvable wikilink is a lint violation with its causes named, because
  an explicit request deserves an explicit refusal.

### Fixed

- **The published front page shows its banner again**
  ([#70](https://github.com/dmarx/luria/issues/70)): `luria site` recognised
  a relative target after `](` and inside `<a href>`, but not inside
  `<img src>` — the form a README reaches its logo by, since markdown isn't
  parsed inside an HTML block
  ([ADR-005](record/decisions.d/ADR-005.md)). The image was neither staged
  nor redirected nor **counted**, so the run reported nothing to place while
  dropping one. Any project whose docs centre an image in raw HTML was
  losing it.
- **The graph view sits above the article, not below it**
  ([#71](https://github.com/dmarx/luria/issues/71)): Quartz stacks its
  sidebars under the content below 1200px, so on most windows — and on every
  phone — the graph the site exists for was the last thing on the page. It
  moves into the content column, directly under the title, uniformly at
  every width, with its parameters retuned for a column twice a sidebar's
  width. `luria site` now writes `quartz.layout.ts` as well as
  `quartz.config.ts`, so a project's layout is Luria's to decide rather than
  whatever the generator defaults to.
- **The landing page has a name.** The README is published as `index.md`,
  and a README that opens with a centred logo gives a site no title to read
  — so the front page was called `index`. It now carries the site title, and
  an alias so anything still pointing at `README.md` keeps resolving.

### Added

- **The published site can wear your brand**
  ([ADR-043](record/decisions.d/ADR-043.md),
  [#13](https://github.com/dmarx/luria/issues/13)): four optional
  `[luria.site]` keys — `icon`, `logo`, `logo_dark`, and a `theme` table that
  merges over the generator's palette by name. An unknown colour name is
  refused with the known ones listed rather than dropped, and a project that
  sets none of them gets exactly the site it had before.
  - **The favicon is rasterized during the build**, from whatever `icon`
    points at, using the `sharp` Quartz already depends on. Point it at the
    vector master: no derived PNG is committed, so none can drift
    ([DP-3](record/principles.d/DP-003.md)).
  - **The logo replaces the site title** in the sidebar, baked once per
    theme. Artwork exposing a `--luria-ink` custom property is re-inked to
    each theme automatically; anything else needs `logo_dark` or is used as
    it stands.
- **Luria's own record wears the brainslug kit**: paper and ink from the
  kit's two colours, the horizontal lockup in the sidebar, and a new
  `luria_project_memory_icon.svg` — the mark on a paper badge, contours
  thickened so the line art still reads at 16px — as the favicon.

### Fixed

- **`actions/site` no longer fails the build for a project with no favicon**
  ([#73](https://github.com/dmarx/luria/issues/73)): the icon lookup used
  `ls … 2>/dev/null | head -1`, and under the step's own `set -euo pipefail`
  an unmatched glob ends the step before Quartz ever runs. Silencing a
  command's stderr reads as handling its failure and isn't. It could not
  bite this repository, which always configures an icon; it would have bitten
  the first adopter who didn't.

### Added

- **Another project's decision is cited as `LU-ADR-013`** — a registered remote
  prefix composed with that project's own code
  ([ADR-016](record/decisions.d/ADR-016.md)). One `[luria.remotes.LU]` entry makes
  it a **first-class reference**: `luria link --fix` writes the URL, `luria
  lint` fails on a bare one, and the citation scan no longer has to guess which
  project a code belonged to.
- **`luria remotes`** — what is configured and how each foreign reference
  resolves; `--refresh` discovers code→filename maps from a **public**
  repository into a committed `remotes.lock.json`; `--check` probes
  reachability. A remote that follows
  [ADR-013](record/decisions.d/ADR-013.md) needs no lockfile: the code *is* the
  filename.
- **Two remotes are registered, and their difference is the point.** `SG` is
  the pilot this package was extracted from — private, filenames not yet
  converted, so `--check` reports it *unverifiable*. `LU` is Luria itself,
  which the `luria init` scaffold cites instead of pasting GitHub URLs into a
  new project's templates, and which `--check` verifies for real. The mechanism
  is exercised by the package, not only by its tests — which is how the
  `*.stub` hole below was found.
- **A citation may name a document before its URL resolves**
  ([ADR-017](record/decisions.d/ADR-017.md)). `SG-ADR-032` 404s today and will land
  when strata-g's record is ported; naming the document is the durable half,
  and the whole set flips to `ok` in one `--check` run when it does.
- **`version:` is standard frontmatter for every scheme**, not just principles.
  Shown in the decision index only when it isn't 1, because a column of ones
  teaches nothing.

### Fixed

- **`*.stub` files are linted.** A stub is the hand-written prose of a
  generated view: the lint skipped it for not being markdown, and skipped the
  page it renders into for *being generated*, so a bare reference written there
  was invisible to both checks at once.
- **A code whose remote has been discovered is no longer guessed.** Once a
  lockfile has been read from a remote, its silence about a code is
  authoritative and the reference stays unlinked and reported.
- **`--check` no longer reports a private repository as a shelf of 404s.** It
  probes the repository once and says *unverifiable* — an anonymous 404 is not
  the claim "this document was deleted".

### Changed

- **Discovery reads public repositories over HTTPS only.** The local-clone
  option is gone: a resolution that depends on what happens to be on somebody's
  disk produces a committed lockfile nobody else can regenerate. A remote Luria
  can't read gets a `url` template, not a credential path
  ([ADR-016](record/decisions.d/ADR-016.md) supersedes
  [ADR-015](record/decisions.d/ADR-015.md)).

### Changed

- **The repository layout now states the read/write boundary**
  ([ADR-021](record/decisions.d/ADR-021.md),
  [#3](https://github.com/dmarx/luria/issues/3)): `docs/` holds everything a
  reader browses — prose plus every generated view — and `record/` holds
  everything a contributor files, each container inside carrying the `.d`
  suffix (`record/decisions.d/`, `record/principles.d/`,
  `record/changelog.d/`, `record/devlog.d/`). What you read at `docs/X` you
  file at `record/X.d`. `CHANGELOG.md` stays at the root, where convention
  puts it.
- A scheme's `output` is now separate from its source `dir`: the decision
  index and its tag pages render into `docs/decisions/` while the ADR files
  stay in `record/decisions.d/`, with link rebasing derived from the actual
  paths. A scheme with no `output` keeps the old collocated layout unchanged,
  so existing projects upgrade without moving anything.
- `README.stub` and `tags.yaml` live with the sources; a stub's links resolve
  from where the index renders.
- The journal's front page now inlines the current book's contents, newest
  entry first, above the shelf of older books — the newest writing is one
  click from the entrypoint instead of two.
- `luria init` scaffolds the new layout; the template's `docs/README.md` and
  `CLAUDE.md` explain the boundary.

### Added

- **A view directory holds only what the generator wrote** — anything else in
  one is a lint violation naming the file and the remedy. This generalizes the
  old orphaned-tag-page check to every view directory, and also catches a
  journal book stranded by a granularity change.
- [DP-9](record/principles.d/DP-009.md) — structure is read before text, so
  affordances are spent deliberately: on shaping attention, on making
  locations discoverable, and as smells to read when they turn inconsistent.
  A structural signal beats a documentary one; the read/write boundary is the
  worked application.

- A new comment directive, `url-ok` — a link whose label is a composed
  foreign code (`SG-DP-18`) but whose URL is hand-written rather than
  constructed is reported as a warning until acknowledged, because a hand URL
  is frozen at writing time. Same shape and scope rules as every other
  directive; stale acknowledgements report themselves. Foreign codes only —
  [ADR-022](record/decisions.d/ADR-022.md) records why it does not widen to
  local codes or arbitrary hand-targeted links.

### Fixed

- The README badges' link target is derived from configuration instead of a
  hardcoded `docs/decisions/README.md`.

### Added

- **The record publishes as a browsable site**
  ([ADR-042](record/decisions.d/ADR-042.md),
  [#13](https://github.com/dmarx/luria/issues/13)): `luria site` stages the
  record as an Obsidian/Quartz vault — pages at their repository paths, plus
  a `quartz.config.ts` derived from `luria.toml` — and the new
  `actions/site` composite action builds it onto GitHub Pages. The citations
  the lint already guarantees are links become a graph, backlinks, full-text
  search and per-tag pages, none of it maintained by hand. Luria publishes
  its own record with the same action adopters get, and the scaffold ships
  the workflow ([ADR-029](record/decisions.d/ADR-029.md)). **One step cannot
  be scaffolded:** set Settings → Pages → Source to "GitHub Actions", or the
  deploy job fails with "Pages is not enabled" while the build stays green.
- **`[luria.site]`, and almost nobody needs it**: the site's title, its
  Pages URL, and the base a link falls back to when it points at a
  repository file the site does not publish all derive from `issue_url` for
  a GitHub project ([DP-3](record/principles.d/DP-003.md)). Only `exclude`
  is genuinely per-project.
- **Decisions carry a record line on the site**: status, date, issue and
  `influenced_by`, rendered under the title. Those facts live in
  frontmatter, which a site renders as nothing — so without it a superseded
  decision reads on the web as current.

### Fixed

- **Generated index links are normalized**
  ([#67](https://github.com/dmarx/luria/issues/67)): a summary rebased for
  the view directory emitted
  `../../record/decisions.d/../../docs/design-principles.md#dp-2` — valid on
  GitHub, which collapses it, and a 404 under any generator that doesn't.
  Twenty links in this repo, invisible for as long as GitHub was the only
  reader. Run `luria index` to pick up the short form.

### Added

- **Published to PyPI** ([ADR-027](record/decisions.d/ADR-027.md),
  [#3](https://github.com/dmarx/luria/issues/3)): `pip install luria`.
  Publishing runs through GitHub trusted publishing — a `publish.yml`
  workflow whose `pypi` environment identity is the whole credential — on
  every GitHub release, gated by a cold-install smoke test that scaffolds a
  fresh project from the built wheel (`init → index → journal new → lint`).

### Fixed

- The scaffold ships inside the package (`luria/template/` in the wheel)
  instead of leaking a bare `template/` directory into `site-packages`,
  where it would have collided with any other package shipping one.
  `luria init` resolves the packaged location first and falls back to the
  repository top level in a checkout.
- A freshly scaffolded project now lints with zero warnings: the
  illustrative wikilinks in the template's CLAUDE.md no longer read as
  dangling codes.

### Added

- **Design principles are fragments, and `docs/design-principles.md` is
  generated from them**
  ([ADR-012](record/decisions.d/ADR-012.md)). One file
  per principle in `docs/principles/`, with frontmatter carrying a `version`
  (principles are living documents — two of Luria's eight are at v2, and now
  say so), `influenced_by` backlinks to the decisions whose experience produced
  them, `history:` for what changed between versions, and an `origin` note.
- **A scheme declares how its view is rendered.** `render = "index"` is the
  browsable shape — a table plus per-tag pages; `render = "document"`
  concatenates the bodies into one page for a set that is read as a whole. This
  is the first exercise of
  [ADR-006](record/decisions.d/ADR-006.md)'s claim
  that a second scheme is a config entry and a directory: no scanner changed.
- **`docs/principles/_template.md`**, and principles scaffolding in `luria init`
  — a fresh project now gets five seed principles as fragments rather than one
  hand-maintained document.

### Changed

- **`luria index` regenerates every scheme's view, not just the decision
  index**, so `luria lint`'s staleness check covers a newly configured scheme
  the moment it exists.
- **Links to a principle use a stable `#dp-N` anchor.** The generator emits
  `<a name="dp-N">` beside each heading, and `luria link` prefers it over the
  heading slug: a principle is a living document, so a heading-derived anchor
  stops resolving the moment the wording moves — silently, which is the
  fail-stale polarity [DP-3](record/principles.d/DP-003.md) rules out. Projects
  whose principles are still one hand-written file keep the heading-slug
  fallback.

### Fixed

- **Tag pages no longer credit a script that doesn't exist here** — the
  generated header named `scripts/ci/build_adr_index.py`, a leftover from the
  corpus Luria was extracted from.

### Changed

- **`ADR-018` is at `v2`.** Its rejection of the endpoint-badge alternative
  cited [ADR-002](record/decisions.d/ADR-002.md)'s per-merge bot commit, which
  over-applied it — that hazard depends on a file being appended to at a marker
  and carrying assigned numbers, and a derived badge file has neither. The
  decision is unchanged; the reason it gives is now the real one (a baked-in
  URL is correct per commit, so a reviewer sees the count move in the diff).
- **Contributions to this repository go through a pull request.** A decision
  record is an interpretation of somebody's intent, and it should be read
  before it becomes what the project believes.

### Added

- **[ADR-019](record/decisions.d/ADR-019.md): a wrong *reason* is corrected in
  place and versioned; a changed *choice* is superseded.** Superseding over a
  bad argument retires a decision still in force and points every citation at
  an identical claim. "Never rewrite a body" objects to *silent* revision — a
  `version` bump with a `history:` note saying what the old version got wrong
  is the opposite of silent.

### Documentation

- **The docs no longer read as "these documents are frozen."**
  [Project memory](docs/project-memory.md) gains a section on what is and isn't
  revisable, with a table of the four shapes — choice changed, reason wrong,
  value reworded, consequence falsified — and **a live example of each from this
  repository**, because a rule a project has never applied to itself is a rule
  nobody has tested.
- **[ADR-001](record/decisions.d/ADR-001.md) is at `v2`.** Its traffic rule said a
  decision is "superseded but never rewritten", which reads as immutability and
  leaves no way to fix a wrong argument short of retiring a decision still in
  force. Narrowed to the case it governs — supersede when the *choice* changes —
  with `history:` recording the over-broad version. The rule about which layer
  holds what is unchanged.
- The decision templates, both index stubs, `CLAUDE.md` and the adoption guide
  now say the same thing, and the scaffold points a new project at Luria's
  worked examples by remote code rather than a pasted URL.

### Added

- **Per-scheme remote mappings**
  ([ADR-023](record/decisions.d/ADR-023.md),
  [#6](https://github.com/dmarx/luria/issues/6)): a remote's code families
  construct independently via `[luria.remotes.X.schemes.Y]` — `dir` for
  file-per-code schemes, `document` plus an `anchor` template for schemes
  whose documents are sections of one assembled page, or a `url` template.
  The anchor defaults to the stable shape Luria's document render emits
  (`dp-{number}`), so a remote on current conventions needs one `document`
  line: `SG-DP-18` now constructs to
  `…/docs/design-principles.md#dp-18` instead of a URL to a file that never
  existed.
- `luria remotes` labels which construction answered per code — "a document
  anchor, per the scheme" — alongside the existing rung labels.
- **uid remotes** ([ADR-024](record/decisions.d/ADR-024.md)): a remote can
  declare its references' shape outright — a `uid` regex, a configurable
  `delim`, and a `url` template that indexes the uid's capture groups by
  position — so `ARXIV-2403.05530` linkifies, lints and `url-ok`s like any
  foreign code. A uid is exact (never zero-padded), has exactly one
  resolution rung (the template; no lockfile, no convention), and an
  unconfigured prefix still never matches.

### Changed

- The lockfile's authority is scoped to what discovery can see: files. A
  document-scheme code absent from the lockfile still constructs — a section
  never appears in a directory listing, so its absence there is not evidence
  ([ADR-016](record/decisions.d/ADR-016.md) unchanged for file-per-code
  codes).
- The remote-level `dir` default moves from `docs/decisions` to
  `record/decisions.d`, following the read/write boundary
  ([ADR-021](record/decisions.d/ADR-021.md)) — defaults mirror Luria's own
  conventions. Remotes with an explicit `dir` are unaffected.
- The `url-ok` acknowledging `SG-DP-18` narrows to its residue: the
  construction now reaches the right document, and the annotation excuses
  only strata-g's legacy heading-derived anchor — the retirement loop
  [ADR-022](record/decisions.d/ADR-022.md) designed, exercised in tests in
  both directions.

### Added

- **Parallel execution** ([ADR-026](record/decisions.d/ADR-026.md),
  [#7](https://github.com/dmarx/luria/issues/7)): one ordered `pmap` over a
  thread pool, applied at three seams — render units in `luria index`
  (a scheme, a journal), per-file scans in the bare-reference lint, and
  per-URL probes in `luria remotes --check`. Results keep input order, so
  reports and rendered views are byte-identical at any width.
  `LURIA_JOBS=1` forces serial execution; `LURIA_JOBS=N` caps the pool.
  Measured: `remotes --check` 6.6s → 2.9s on this repo's citations; index
  and lint unchanged at today's cardinality (the seams there are structure
  for growth, as the issue asked).

### Added

- **A document can opt out of reference checking**
  ([ADR-033](record/decisions.d/ADR-033.md),
  [#37](https://github.com/dmarx/luria/issues/37)): `unlinted-file:` exempts
  a whole page from the bare-reference lint, wikilink handling and the
  reference-status scan — the blunt tool for a fixture-heavy or vendored
  document where a directive per code is maintenance without information.
  File-scoped only (backticks are already the narrow form; a bare
  `unlinted:` is reported as misuse), and the exemption is **counted**: the
  reference report lists every opted-out file and the lint prints the count,
  so the report stays a complete account of what nobody is checking
  ([ADR-007](record/decisions.d/ADR-007.md)).
- **Fixture codes get their own prefix**
  ([ADR-034](record/decisions.d/ADR-034.md),
  [#38](https://github.com/dmarx/luria/issues/38)): `FX` is registered as a
  remote whose every code resolves to the fixture-codes note in the
  directives doc, so an example like `FX-ADR-032` is a first-class reference
  that needs no `unresolved-ok` and can never collide with the real
  sequence. The template scaffold ships the same entry. Mechanizes what
  filing the real [ADR-032](record/decisions.d/ADR-032.md) taught the hard way, when five directives using
  that number as a specimen went stale at once.

### Added

- **A hand-filed journal entry heals itself** ([ADR-031](record/decisions.d/ADR-031.md),
  [#33](https://github.com/dmarx/luria/issues/33)): `luria index` populates an
  empty `created:` from the entry's path — the path is derived from the
  timestamp, so it is the one witness left — and the lint error names that
  remedy instead of asking a human to retype what the tree already states. A
  field that *disagrees* with the path is still an error: two witnesses in
  conflict is a judgement, not a mechanical fix.

### Changed

- **The status reports are committed views, and the README badges land on
  them** ([ADR-032](record/decisions.d/ADR-032.md),
  [#35](https://github.com/dmarx/luria/issues/35)): `luria index` renders
  `docs/reports/pending-decisions.md` and `docs/reports/reference-status.md`
  with every other view, the lint fails when they are stale, and each badge
  links to the report that explains its number. Everything a report names is
  a link — the flagged decision, every citing line, every pending code. The
  reports carry no clock (ages read "open since <date>"), because a committed
  view that embeds today's date goes stale at midnight on every branch at
  once ([DP-2](record/principles.d/DP-002.md)). The default `reports` path
  moves from `build/doc-reports` to `docs/reports`; `luria reports` still
  writes them standalone for the CI artifact.

### Changed

- **Status enforcement is a dial** ([ADR-035](record/decisions.d/ADR-035.md),
  [#40](https://github.com/dmarx/luria/issues/40)), superseding
  [ADR-007](record/decisions.d/ADR-007.md)'s "warnings, never able to fail a
  build": the warn-first posture stays the default, and `[luria.lint]
  fail_on` promotes named warning classes — `retired-citations`,
  `unresolved-codes`, `hand-written-urls`, `stale-directives`,
  `pending-documents`, `unlinted-files` — to lint failures. Only
  unacknowledged rows ever fail, so `inactive-ok:` and its siblings become
  the way to state a deliberate exception to a rule with teeth. An unknown
  class name in `fail_on` is itself a lint error naming the vocabulary. The
  scaffolded `luria.toml` documents the knob.

### Changed

- **The CLI is a tiered eight commands instead of a flat eleven**
  ([ADR-030](record/decisions.d/ADR-030.md)): six for contributors (`lint`,
  `link`, `index`, `journal`, `remotes`, `init`) and two labelled as CI's
  (`reports`, `collect`) in `luria --help`, the README and the scaffolded
  CLAUDE.md. The surface had been one command per module — the package layout
  projected onto the interface — and three of the names claimed workflows
  nobody had.

### Removed

- **`luria badges`, `luria ref-status`, `luria pending`.** Each was already
  subsumed: `luria index` writes the badges and `luria lint` checks them
  ([ADR-029](record/decisions.d/ADR-029.md)); both status reports print as
  lint warnings and land in full in the `luria reports` artifact
  ([ADR-007](record/decisions.d/ADR-007.md), corrected to v2). Removed
  outright, not deprecated — a name that answers is a name that still
  exists, and there is no workflow to migrate. The modules keep their entry
  points (`python -m luria.ref_status --all` is still the interactive dig),
  and the `ref-status` and `pending` make targets are gone.

### Added

- **Luria: the project-memory machinery, extracted from
  [strata-g](https://github.com/dmarx/strata-g) as a reusable package.** The four
  layers ([ADR-001](record/decisions.d/ADR-001.md)), the
  fragment convention ([ADR-002](record/decisions.d/ADR-002.md)),
  the generated decision index
  ([ADR-004](record/decisions.d/ADR-004.md)), the
  reference-hyperlink lint
  ([ADR-005](record/decisions.d/ADR-005.md)), the
  retired-document and pending-decision reports
  ([ADR-007](record/decisions.d/ADR-007.md)), and the
  `inactive-ok` / `unexempt` directive vocabulary
  ([ADR-008](record/decisions.d/ADR-008.md)).
- **`luria` CLI** — `lint`, `link`, `index`, `ref-status`, `pending`, `reports`,
  `collect`, `init`. `luria lint` is the only one that can fail.
- **`luria init`** scaffolds the record into a project that has none, and never
  overwrites: a scaffolder that clobbers is one nobody dares re-run.
- **Everything project-specific is configuration**
  ([ADR-006](record/decisions.d/ADR-006.md)): paths,
  issue URL, code globs, fragment directories, and reference schemes. A second
  scheme (RFC, SPEC) is a `luria.toml` entry and a directory.

### Documentation

- **The name.** The package was very nearly `chester`, after Chesterton's Fence;
  [ADR-010](record/decisions.d/ADR-010.md) records that
  reasoning and [ADR-011](record/decisions.d/ADR-011.md)
  supersedes it — Luria, after *The Mind of a Mnemonist*, because the name should
  point at the faculty rather than at one failure it prevents, and because the
  book's cautionary half (a memory that never forgets and never abstracts becomes
  unusable) is the design brief.

### Fixed

- A literal `|` in a decision's `summary:` (or status note) no longer breaks its
  row in the generated index and tag pages — the renderer escapes cell content,
  and normalises an author's hand-escaped `\|` rather than double-escaping it
  ([#14](https://github.com/dmarx/luria/issues/14)).

### Added

- Fragment directories can declare a collection style
  ([ADR-028](record/decisions.d/ADR-028.md)): `append` (unchanged default —
  narrative order, marker at the end) or `changelog` — one `## <date>` batch
  per collection inserted right after the marker, newest batch first,
  fragments newest-first within it, and a stub-only batch emits nothing
  rather than an empty date heading. Luria's own changelog now collects in
  the changelog style.

### Added

- **Journals** — dated entries that persist, rendered into one generated book
  per period plus an index ([ADR-020](record/decisions.d/ADR-020.md)). Configure one
  with `[luria.journals.<name>]` (`dir`, `output`, `granularity` of
  `year | month | day`, `title`, `blurb`); entries live at
  `<dir>/yyyy/mm/dd/hhmmss.md`, so identity is the authoring timestamp and
  ordering is a property of the record rather than of commit order.
- `luria journal new "A title"` files an entry at the current timestamp,
  stepping forward a second on collision; bare `luria journal` reports what is
  filed and which books it renders to. `make journal` runs the latter.
- Two lint checks: a journal entry's path must agree with its `created:` and it
  must carry a `title:`; and `version:` must agree with `history:` — a bumped
  version with nothing saying what changed is a silent revision wearing a
  version number ([ADR-019](record/decisions.d/ADR-019.md)).

### Changed

- **The devlog is now a journal, not a collected view.** `docs/devlog.md` is
  replaced by `docs/devlog/README.md` and one book per month; entries are no
  longer consumed, so the view is regenerated by `luria index` and a hand edit
  to it is a lint failure. The seven existing fragments were migrated with the
  timestamps of the commits that added them.
- `luria init` scaffolds the journal: `template/luria.toml` gains
  `[luria.journals.devlog]`, and `devlog.d/_template.md` documents the entry
  shape rather than a branch-slug filename.
- `Config.is_historical()` is now the one place deciding which files are dated
  records and therefore out of scope for `luria ref-status`. It covers journals,
  whose entries are nested and which the previous `path.parent` test could not
  see.

### Documentation

- [ADR-002](record/decisions.d/ADR-002.md) and
  [ADR-012](record/decisions.d/ADR-012.md) corrected in place (v2, with `history:`):
  both cited the devlog as an example of a *collected* view. Neither choice
  changed — [ADR-012](record/decisions.d/ADR-012.md)'s distinction is precisely what
  [ADR-020](record/decisions.d/ADR-020.md) applied.
- `docs/adopting.md` gains a section on adopting into a project that already has
  a devlog, including how to recover fragments' real authoring times and the two
  traps in doing so (committer time zones, and links written for the old
  collected file's directory).

### Changed

- **The README's two record badges are counts now, not adjectives**
  ([ADR-018](record/decisions.d/ADR-018.md)). "generated index" and "versioned"
  were assertions that could never be false; they are replaced by **needs
  decision** (`Proposed` + `Deferred`) and **cited but retired** (retired
  documents still cited without an acknowledgement). Zero is green, non-zero is
  amber — neither number is a failure.
- **`luria pending` covers every scheme**, not just decisions. A `Proposed`
  principle is an open question in exactly the same way, and its rows are keyed
  by code (`ADR-012`, `DP-004`) rather than by ADR number.

### Added

- **`luria badges`**, and `luria index` regenerates the counts into a
  `<!-- luria:badges -->` region. The numbers are baked into static shields
  URLs — no endpoint to configure and no committed JSON — and `luria lint`
  fails when the region disagrees with the record. Baked in rather than served
  means the count is correct *per commit*, so a pull request shows its own
  numbers rather than the default branch's.

### Added

- **A cited code that names no document is now reported** rather than silently
  dropped ([ADR-014](record/decisions.d/ADR-014.md)). It shows up in `luria lint`,
  `luria ref-status` and the CI artifact. A warning, never an error — a typo,
  another project's decision and an illustrative code look identical to a
  scanner, and only a human can tell them apart.
- **`unresolved-ok:`** retires a deliberate one, at the same three scopes as
  `inactive-ok:` and with the validity check inverted: it is malformed when it
  names a code that *does* resolve. Both counts are printed on a clean run, so
  "nothing to report" can never mean "everything was silenced".
- **Badges** on the README: CI status, Python version, licence, and links to
  the two generated views. Plus the `LICENSE` file `pyproject.toml` has been
  claiming all along.

### Fixed

- **Ten stale references to the ancestor project's numbering**, left in ported
  docstrings — `ADR-187`, `ADR-188`, `ADR-123` and `ADR-158` each cited a
  decision that says the right thing in the wrong repo. One was a *link* to
  `adr-123-adr-status-vocabulary-docs-lint.md`, a file that has never existed
  here; the reference lint skipped it because it was already a link. All found
  by the new report on its first run.
- **A code inside a URL is no longer read as a citation.** Linking out to
  another project's decision is the correct way to name a foreign document, and
  the URL contains its code — without this, the `luria init` template failed
  its own scaffolded lint the moment its comments pointed at Luria's docs.

### Changed

- **`pip install luria` → `pip install git+https://github.com/dmarx/luria`** in
  the README and the adoption guide. The package is not on PyPI, and a README
  that ships a command which 404s is the drift this repo is about.

### Changed

- **A document's filename is its code and nothing else** — `ADR-013.md`, not
  `adr-013-a-documents-filename-is-its-code.md`
  ([ADR-013](record/decisions.d/ADR-013.md)). A slug in the filename is a third copy
  of the title that no tool reads and that a rename plus every inbound link is
  needed to correct, so it never gets corrected.
- **The title moves into a `title:` frontmatter field**, which the generated
  index and principles document prefer over the body's `#` heading. The heading
  falls back in — a project mid-adoption, or one that never adds the field,
  still renders a title rather than a blank cell.
- **Filename decoding lives on `Scheme`** (`filename()`, `number_of()`,
  `documents()`). Five separate places had grown their own regex for it.
  `number_of()` reads legacy `adr-010-a-slug.md` names too, so adopting Luria
  is not a rename-everything-first proposition.

### Added

- **`luria lint` reports a `title:` that disagrees with its body heading**, and
  a missing `title:`. The heading has to stay — someone opening the file alone
  needs one — so the two copies get a guard rather than a merge: rung 2 of
  [DP-3](record/principles.d/DP-003.md), since rung 1 isn't available.
- **`tests/test_lint.py`**, covering the new check in both directions and
  across both schemes.

<!-- One fragment per contribution (ADR-002). -->

### Changed

- The reference-status report stops calling a Proposed document "retired"
  ([#63](https://github.com/dmarx/luria/issues/63)): the page is titled "Reference status", its first section —
  "Documents cited while not in force" — spells out the *not yet* vs *no
  longer* split, exclusions read as "Not listed: N citations someone has
  already vouched for", per-code tallies say which sites are marked
  deliberate instead of "acknowledged elsewhere", and counts pluralize as
  prose. The README badge follows: "cited, not in force".

### Changed

- **Both CLAUDE.mds are maps now, not copies**
  ([ADR-037](record/decisions.d/ADR-037.md), part of
  [#45](https://github.com/dmarx/luria/issues/45)): a short list of links to
  the authoritative docs, the invitation to run `luria --help` for the
  current API, and three one-line ground rules — plus the statement that
  when the file disagrees with the docs or the CLI, the file is the one
  that's wrong. The restated command block and doctrine walkthroughs are
  gone; they had drifted twice in one week, exactly as
  [DP-3](record/principles.d/DP-003.md) predicts for hand-maintained
  copies. The scaffolded `template/CLAUDE.md` gets the same treatment,
  mapping an adopting project instead of this one.

### Removed

- **The Makefile** ([ADR-038](record/decisions.d/ADR-038.md)): its "run what
  CI runs is `make <target>`" doctrine stopped being true when
  [ADR-029](record/decisions.d/ADR-029.md) moved the docs jobs into composite
  actions, leaving one `make test` line wrapping pytest and a set of targets
  that restated CLI one-liners and drifted twice in a week. ci.yml runs
  pytest directly; `luria --help` is the one list of what you can run.

### Added

- **`luria init` speaks up about a kept CLAUDE.md**: it never overwrote
  existing files, but the one file an agent reads first deserved more than a
  silent skip — when CLAUDE.md exists, init now prints a pointer at the
  scaffolded map shape (links + `luria --help`) and suggests asking your
  agent to fold it in. The recommendation goes to stdout, where permission
  isn't needed; the file is never touched.

### Added

- **`luria new [kind]` scaffolds an entry anywhere the record takes one**
  ([ADR-036](record/decisions.d/ADR-036.md),
  [#42](https://github.com/dmarx/luria/issues/42)): the journal by default,
  any configured scheme by prefix (`luria new adr` copies `_template.md` to
  the next free number and stamps the date), any fragment directory by name
  (`luria new changelog` names the file after the branch). It computes only
  what a machine can know, prints the path, and leaves the content to a
  markdown-aware editor; `--title`/`--status`/`--summary`/`--tags` exist for
  tools driving the CLI, never as requirements. Kinds derive from
  `luria.toml`, so a new scheme scaffolds for free. This fragment and its
  devlog entry were created with it.

### Removed

- **`luria journal`** — subsumed by `luria new` and removed without a shim
  ([ADR-030](record/decisions.d/ADR-030.md)); `python -m luria.journal`
  remains for the interactive look at what is filed.

### Changed

- **The CLI is driven by Fire** ([ADR-039](record/decisions.d/ADR-039.md),
  proposed — this ships as a draft PR): every command is a plain typed
  function (`<module>.run`), flags and help derive from signatures and
  docstrings, and the hand-rolled dispatcher plus every module's argparse
  layer are deleted (~150 lines). Failure is signalled by `SystemExit`
  only — Fire prints return values, and a CI gate's exit code is not
  output. Every existing invocation spelling (`--fix`, `--check`,
  `--commit`, `new adr --title …`) parses identically; help output becomes
  Fire's house format. `fire>=0.7` joins PyYAML as a runtime dependency.

<!-- One fragment per contribution, named changelog.d/<branch-slug>.md. Keep
     only the headings that apply; delete the rest. Collected into CHANGELOG.md
     on a cadence, never on every merge (ADR-002).

     No user-facing changes? Replace everything with a single HTML comment
     saying why. A stub collects to nothing, which keeps "every contribution
     files a fragment" enforceable without inventing an entry. -->

### Added

- [ADR-040](record/decisions.d/ADR-040.md): the migrations doctrine — how schemes
  get renamed and documents move between them (mapping-driven sweeps,
  `formerly:` as identity, full rewrite including history, a rung ladder from
  prose relabel to `luria migrate`). Doctrine only; the machinery lands per
  the ladder, starting with rung 1.
- [ADR-041](record/decisions.d/ADR-041.md): the bug protocol — a defect enters
  the record as an issue carrying a minimal working example before any fix,
  the response is classified on the [ADR-035](record/decisions.d/ADR-035.md) ladder, and the fix PR turns the
  MWE into a regression test. First live run: the journal link-frame bug.
- [DP-010](record/principles.d/DP-010.md): defaults follow the failure mode
  — guards ship on and are opted out of visibly at the site; disclosures
  ship off and are opted into by a config line; either deviation is written
  down where it applies.

### Documentation

- Both CLAUDE.mds (this repo's and the template's) rewrite the hyperlink
  ground rule as "never hand-write a link target" — bare codes and
  `[[CODE|label]]` wikilinks, with the fixer owning every target because
  only it knows which render frame a target must resolve in — and add a
  fourth ground rule: a guard that keeps catching the same mistake is a
  bug report about the workflow, and the fix belongs upstream of the guard.
  Prompted by four wrong-frame links in one day, all hand-written, all
  wanting a prose label the (previously undocumented) labeled-wikilink
  syntax already provides.
- Both CLAUDE.mds now open with a read-this-first directive: load the full
  design-principles document into context before anything else — the
  principles are the one part of the record the map assumes rather than
  links.

### Added

- **Drop-in CI for the record** ([ADR-029](record/decisions.d/ADR-029.md)): `actions/generate` regenerates the
  views, commits and pushes them as the bot, and outputs the SHA a checking
  job must read (fork PRs get a warning and an un-regenerated SHA instead of a
  403); `actions/lint` runs `luria lint` and uploads the status reports. The
  `luria init` template workflow is now the full recommended shape built from
  those actions — it previously scaffolded a verify-only lint, handing every
  new adopter a gate with nothing keeping it satisfied — and luria's own
  `ci.yml` runs the same two actions by local path, so the scaffolded workflow
  is the one this repository lives on ([ADR-009](record/decisions.d/ADR-009.md)).
- `luria/ci.py`: luria notices when it is being read in a build. Detection is
  crude on purpose (`CI` plus the vendor variables) and only ever changes what
  is *said* — no write and no exit code depends on it.

### Fixed

- **The staleness remedy now names the half that matters: the output has to be
  committed.** `stale — run luria index` is complete advice in a working copy
  and half an answer in a build. Under CI the message names both legitimate
  routes — regenerate locally, or give CI a generation job — and warns against
  the specific broken shape: the generator dropped into a checking job with
  nothing committing its output, which discards the result *and* leaves a
  following `luria lint` comparing the generator against itself
  ([#21](https://github.com/dmarx/luria/issues/21), [#23](https://github.com/dmarx/luria/issues/23)).
- Bare `luria badges` says on **stderr** that it only printed. As a `- run:`
  step it looked exactly like a write and exited 0 having done nothing
  ([DP-1](record/principles.d/DP-001.md)). Stdout is unchanged, so redirection still works.

### Documentation

- [`docs/adopting.md`](docs/adopting.md)'s CI section leads with the scaffolded workflow and the
  two actions, and keeps what stays in the caller's hands: the fork-safe
  checkout ref (a fork's head branch does not exist in the base repo — the
  checkout fails before any push guard can help), the `needs:` + `sha` handoff
  (a `GITHUB_TOKEN` push does not retrigger workflows), and the warning never
  to write GitHub's skip markers into a commit message you author.
