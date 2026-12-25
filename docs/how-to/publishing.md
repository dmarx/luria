# How to publish and export a record

Publishing should derive views from the record, not create a competing source.

## Regenerate repository views

```console
$ luria index
```

This rewrites the views luria still writes itself: the page of a `render: document` scheme (this record's principles document), the record description, the configuration reference, and the README badges.

Every other page is mantle's publication's: a scheme's index and its pages
per value, a journal's books, a chain's page, a pattern's outline, and any
composed file such as CLAUDE.md. Each is a binding under `views.yaml`
`files:`, written by `mantle publish` (mantle's `publish` action, run after
`luria index`), and luria leaves that file to mantle: it doesn't write it,
report it stale, or sweep it ([ADR-171](../../record/decisions.d/ADR-171.md)). `luria init` writes a `views.yaml`
binding the index of each scheme it scaffolds and the books of each journal.

It does not stage the site, export the database, or collect fragments. Those are separate commands — `luria site`, `luria export` and `luria collect` — each run on its own.

## Stage a published site

```console
$ luria site
```

Luria stages the record as a [Quartz](https://quartz.jzhao.xyz/) vault — `content/`, `quartz.config.yaml`, `custom.scss` and `static/` — under `build/site/` (`--out DIR` puts it elsewhere). Staging is not building: the vault is input for Quartz. To build it by hand, lay it over a Quartz checkout the way the site action below does (`content/` replacing Quartz's own, `quartz.config.yaml` at the root, `custom.scss` into `quartz/styles/`, `static/` merged into `quartz/static/`), then run `npm ci` and `npx quartz build` there.

In CI, the scaffolded `.github/workflows/pages.yml` does it for you: the `dmarx/luria/actions/site` action stages the vault and builds it with a pinned Quartz, and the workflow's deploy job publishes the result to GitHub Pages. It runs after the Docs workflow completes on the default branch, so it builds from the views that job just committed. Pages must be enabled in the repository settings with "GitHub Actions" as the source. [Adopting](../adopting.md#pagesyml--publish-the-site) has the details.

The governing design preserves repository-relative link semantics and distinguishes source files from the views they render into ([ADR-042](../../record/decisions.d/ADR-042.md)).

## Configure whether the record is published

The `site` table controls publishing, title/base/source URLs, exclusions, and optional branding; the [configuration reference](../configuration.md) lists its keys.

A record can opt out of web publication while remaining fully governed in its repository:

```yaml
site:
  publish: false
```

`publish: false` changes what the lint expects, not what `luria site` does: the lint stops reporting that the README never links the site (`unlinked-site`), and stops warning when `site.exclude` withholds pages that citations resolve to. `luria site` still stages a vault if you run it; not publishing means not running the Pages workflow.

## Export for analytical querying

```console
$ luria export
```

This writes a SQLite database to `build/record.sqlite` (`--out PATH` puts it elsewhere): every document, field, typed edge, citation and journal entry, rebuilt from scratch on each run.

Treat that database as a projection:

```text
repository source record
        ↓
SQLite
```

Do not make the export an independent authority, and do not commit it.

## Publish chains

A chain's page is a `layout: chain` binding in `views.yaml`, written by
mantle; [chains](chains.md) has the binding. As a page it is useful
longitudinal navigation:

- succession,
- branches,
- rivals,
- facets,
- line invariants.

## Pending decisions

luria wrote a pending-decisions report until 3.0. It is now a page the
publication lays out like any other composition: a passage for its prose
and the SQL that lists the rows ([ADR-171](../../record/decisions.d/ADR-171.md)). This record's is the passage
[SEC-006](../../record/passages.d/SEC-006.md) and the `pending-decisions` binding in `views.yaml`. To lay one out:

1. File a passage (`luria new sec "Documents awaiting a decision"`) with
   the page's prose, and in its frontmatter the queries it shows, in order:

   ```yaml
   query: [pending-scope, pending-uncovered, pending-count, pending-by-scheme, pending-uncited]
   ```

2. Bind it in `views.yaml`, where the README badge will find it by its
   name:

   ```yaml
   files:
     pending-decisions:
       output: docs/reports/pending-decisions.md
       layout: composition
       root: SEC-006
   ```

3. Name the rows once under `tables:`, and the queries over them under
   `queries:`. mantle's `groups` table says which status words are in each
   scheme's `undecided` group (your record's `pending:` name), and
   `citations` holds every citation site the export counts:

   ```yaml
   tables:
     pending: >-
       SELECT d.code, d.scheme, d.status, d.title, d.date,
              (SELECT count(*) FROM citations c WHERE c.code = d.code AND c.resolves = 1) AS cites
       FROM docs d JOIN groups g ON g.scheme = d.scheme AND g.field = 'status'
            AND g.name = 'undecided' AND g.value = d.status
   ```

   This record's `views.yaml` has the five queries the passage names: the
   statuses each scheme counts, the schemes with no `undecided` group, the
   count, a table per scheme oldest first, and the documents nothing cites.

The two other reports have no page: what `reference-status` listed is
`luria lint`'s citation and directive warnings, and what `unbound-lineage`
listed is its `unbound-relations` and `unbound-lines` rows, each with its
sites. `paths.reports` is refused; `luria upgrade publication` deletes it.

## Upgrade a 2.x record

luria 3.0 refuses a `luria.yaml` that still asks luria for a page: a
scheme's `output` with `render: index` (or no `render`), `views:`, a
journal's or chain's `output`, a pattern's `output`. The refusal lists each
key with the `views.yaml` binding that replaces it. One command makes the
move:

```console
$ luria upgrade publication
```

It writes each binding into `views.yaml` and deletes the key from
`luria.yaml`; a page it cannot map to one of mantle's layouts (a declared
view on a custom template) it names instead, for you to bind by hand. A
rerun reports nothing to move. Then add mantle's `publish` action after
`luria index` in the generate job, as the docs workflow `luria init`
scaffolds does, and run
`luria lint`: a page still stamped as written by `luria index` that nothing
binds is reported, so none is left behind as an orphan nobody regenerates.
