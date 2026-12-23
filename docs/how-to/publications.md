<!-- docs/how-to/publications.md -->
# How to declare publications

`luria.yaml` says what a record *is*: its schemes, fields, journals,
chains and patterns, and the addresses its documents render at. A
**publication** says what is *rendered* from it. A record can declare
several publications, and `luria index` runs them one at a time or
together ([ADR-tmpihlhi](../../record/decisions.d/ADR-tmpihlhi.md)).

A record that declares no publications has one implicit publication. It
runs every renderer over `luria.yaml`'s own `views:`, which is how luria
behaved before publications existed.

## Move the views into a file

```console
$ luria upgrade publications
```

This writes `record/publications.d/default.yaml` and moves `luria.yaml`'s
`views:` block into it, along with the comments above the block. In
`luria.yaml` the block is replaced with:

```yaml
publications:
- record/publications.d/*.yaml
```

The upgrade keeps the change only if the record renders the same paths
afterwards. Add `--dry-run` to see the result first.

## What a publication file holds

```yaml
# record/publications.d/repo.yaml
name: repo                 # defaults to the file's stem
renders: [record, readme]  # luria's own renderers this publication runs
views:                     # the `views:` grammar, unchanged
  bootloader:
    template: record/views.d/CLAUDE.md.j2
    output: CLAUDE.md
```

`renders` names luria's built-in renderers. Each one writes at the
addresses `luria.yaml` gives:

| renderer   | what it writes |
|------------|----------------|
| `indexes`  | scheme indexes, and `render: document` documents |
| `books`    | journal books |
| `chains`   | chain documents |
| `patterns` | pattern pages (`patterns.NAME.output`) |
| `reports`  | the status reports (`paths.reports`) |
| `record`   | the record description, and the configuration reference where the schema lives |
| `readme`   | the marked regions of README.md |

Template paths resolve from the project root, wherever the publication
file lives.

## Committed and build publications

A publication with no `out:` is **committed**. It writes into the tree,
and `luria index --check` holds it to what is committed. The lint treats
the outputs of every committed publication as generated, and everything
else as a source.

A publication with `out: DIR` is a **build** publication. It writes every
output under `DIR`, at the same relative path it would have in the tree,
and leaves the tree untouched. It is never checked, the lint never sees it,
and it runs only when you name it:

```yaml
# record/publications.d/markdown.yaml
out: build/markdown
renders: [indexes, books, chains, patterns, reports]
```

```console
$ luria index --publication markdown
```

Links from a build publication's pages into the sources are relative to the
tree, so they work only when the build directory sits where the tree would
be, or once a consumer stages it.

Two committed publications may not declare a view with the same name, or
write the same path. A build publication is checked only against itself.

## Running them

```console
$ luria index                          # every committed publication
$ luria index --publication repo       # just this one
$ luria index --check --publication repo
```

The generate action takes the same selection as `publication:`.

`luria concretize` renders no view. A workflow that wants the views to show
the new codes runs `luria index` after it.

## Dropping a renderer

When you remove a renderer or a view from the committed publications, its
files in the tree are no longer generated. The lint then reads them as
sources, so delete them in the same change.

## Pins

A pinned view's endorsement is stored beside its publication file, as
`<stem>.lock.json`. Two publications can therefore pin views of the same
name. The implicit publication keeps using `views.lock.json`.
