---
status: 'Proposed'
title: "What a pass reads from a file is cached by the file's content, and a run rescans only the files that changed"
version: 1
tags:
- mechanism
date: '2026-12-18'
summary: >-
  Proposed, and applied to the five most expensive per-file passes. What a
  pass reads from one markdown file is a fact: what the file says, never
  whether it resolves, so it depends on the file's text, its path and the
  config alone. Facts are kept in .luria/cache/, keyed by the text's digest
  in a namespace of luria's source, the config text and the root, and a run
  recomputes only the facts of files that changed. Resolution, derived
  aliases and directive expiry are worked out on every run. On nucleation a
  warm lint took 200 s against 297 s with the cache off, with identical
  output. Rejected: the in-process caches keyed on mtime (they persist
  nothing, and a checkout resets every mtime), a database of relations (the
  relational checks are milliseconds already), caching findings (they depend
  on other documents) and committing the cache.
influenced_by:
- ADR-103
- ADR-092
- ADR-127
---

# ADR-tmp5xf5t: What a pass reads from a file is cached by the file's content, and a run rescans only the files that changed

## Context

[ADR-103](ADR-103.md) made one reader for a document. That reader parses frontmatter once
per revision per process. It does not scan the text, and every check that
needs the text reads and scans the file itself: the citation scan
(`ref_status._scan`), the bare-reference lint (`check_bare_refs`), the
relation survey (`annotations.survey`), and the split-code and
legacy-spelling scans in `doc_refs`. Each pass masks the same code spans,
URLs and directives in the same text, in its own way. Nothing persists
between runs. The in-process caches key on `(mtime, size)`, which a fresh CI
checkout resets for every file.

Measured on nucleation (dmarx/nucleation at 383bdc68: 15,093 source files,
95.6 MB without journals) on a 4-core container, with luria at 2.0.0:

- `luria lint` took **6 min 16 s** wall time and 105 s of main-thread CPU.
- A py-spy profile (20 Hz, every thread) puts about 110 thread-seconds in
  scanning prose for citations: `ref_status.scan` 59, `check_bare_refs` 50,
  `annotations.survey` 22, overlapping. Another 44 go to reading documents,
  30 to `copy.deepcopy` of the cached frontmatter handed to each caller,
  and 52 to `Path.stat`, mostly `facts.fingerprint()` stat-ing every document
  each time the facts are asked for.
- The logic core's facts and solves ([ADR-127](ADR-127.md)) took about 49 s inclusive,
  about 25 s of it CPU.
- Reading and parsing every frontmatter block from scratch takes **1.4 s**
  with libyaml, and stat-ing every file 25 ms.
- With the relations in a database, the relational checks themselves are
  milliseconds: a dangling reference 6.5 ms, a missing `superseded_by` 0.9
  ms, an invariant across an edge 4.9 ms, a uniqueness check 0.3 ms
  (SQLite, 22 MB). Transitive dependents of every undecided document take
  0.44 s as a breadth-first search in Python, against 34 s as a recursive
  query in SQLite and 14.5 s as Cypher in LadybugDB.

So the cost is not where the relations are stored. It is scanning the
prose, several times per run, on every run, including all the files a pull
request did not touch.

## Decision

**A fact is what one file says, never whether it resolves.** Whether
`LIT-2658` names a document, whether a directive excuses anything, whether a
derived alias such as `LIT-Paluck-2017-1420` names `LIT-1420`, and whether a
directive has expired all depend on other files or on the day. They are
worked out on every run from the facts, and that work is cheap: the
measurements above are milliseconds to a second. A fact depends on the
file's bytes, its path and the configuration alone, so it can be reused for
as long as none of them changes.

**Each per-file pass splits at that line, and its fact is kept.** A pass that
scanned text and resolved what it found in one function becomes a scan,
whose result is the fact, and a resolution run over it.
`fact_cache.memo(kind, path, text, compute)` returns the fact from the cache
or computes and stores it. The passes split so far are the ones that cost
the most on nucleation:

- `directives`: every directive in a file, parsed. Which names a caller wants
  and whether one has expired are asked of the parse.
- `refs`: the references the bare-reference lint and the link fixer find
  (`doc_refs.find_refs`). A file whose `unexempt:` directive carries a date is
  not cached, because its mask depends on the day.
- `citations`: the citation scan's sites, its annotations' codes, and its
  `unlinted-file:` directives (`ref_status`).
- `annotation-citations`: the citations in a body that the relation survey
  reads, before their codes are canonicalised.
- `split-codes`: the candidates for a code split across a line, before asking
  whether the joined code names anything.

These still scan separately and differently, so there is not yet one place
that decides what a span is ([DP-004](../principles.d/DP-004.md)). Folding them into one scanner is
about consistency rather than speed, and is left for later. Any other pass
can join by splitting the same way.

**The key is the content.** A fact is stored under `(kind, path)` with the
digest of the text, in a namespace made of luria's own source, a digest of
the config text the record was loaded from, and the root. A change to any of
them is a miss. A config change invalidates every fact, which is coarse and
correct. The root is in the namespace because a fact can carry an absolute
path (a `Directive` does). Within a run, a writer's new text is a new key,
so `repair` and `link --fix` need do nothing to keep the cache right.

**Only markdown is cached.** A code file's directives can depend on whether a
tree-sitter grammar is installed, and on whether it could be fetched
(`luria.syntax`), which is not a fact of the file. Markdown never consults
one, and on a record it is nearly every file.

**The cache is a view of the sources and never one itself** ([DP-002](../principles.d/DP-002.md)). It
is `.luria/cache/scan.sqlite`, one row per `(kind, path)` so it holds one
generation and does not grow with history. `.luria/` writes a `.gitignore`
of its own, so git ignores it in every record without a step in `luria
init`, which matters because the generate action runs `git add -A`. It is
safe to delete. The `generate` and `lint` actions restore it before running
and save it afterwards (`cache: "false"` turns that off).

**A cached run must say exactly what an uncached one says.**
`LURIA_NO_CACHE=1` computes every fact and touches no file. Before adoption
the comparison was fired on this record and on nucleation, with the cache
off, cold and warm.

## Alternatives considered

- **The status quo: in-process caches keyed on mtime.** Each pass still scans
  the text itself, nothing survives the process, and a fresh checkout makes
  every mtime new. [ADR-103](ADR-103.md) already took this as far as parsing goes.
- **Store the relations in a database and validate there.** Measured above:
  the relations of nucleation fit in 6 MB and the checks over them are
  milliseconds, but they were never the cost. The database would also have
  to hold luria's *resolved* relations. `LIT-Paluck-2017-1420` is an alias
  of `LIT-1420`, and `LIT-2658 (the new LIT for Smith 2012)` is read as
  `LIT-2658`, so it would still be a cache of luria's reading of the
  files, with an extra engine to keep in step.
- **Cache findings instead of facts.** A finding about one file depends on
  others: a citation dangles because a document was retired. Reusing it
  would need a dependency graph between files to know when to invalidate
  it. Reusing facts needs none, because the cross-file work is redone each
  time, and that work is cheap.
- **Key by mtime and size.** Wrong after a checkout, a rebase or a tool that
  restores mtimes. [ADR-092](ADR-092.md) refused a module-level cache because it "would
  outlive the edit that invalidates it". A content key cannot outlive an
  edit, which is why a persistent cache is safe here and was not there.
- **Commit the cache.** It would be a projection that drifts ([DP-003](../principles.d/DP-003.md)) and
  a file every pull request conflicts on.

## Consequences

- **Measured on nucleation** (383bdc68, `lint.network: never` so the runs
  are comparable, 4 cores): 297 s with `LURIA_NO_CACHE=1`, 306 s cold
  (computing and writing every fact), and **200 s warm**. Output was
  byte-identical across the three apart from one line whose day count moved
  past midnight. The cache is 67 MB. With the network left on, two runs an
  hour apart disagreed on what arXiv answered, so the network checks were
  switched off to compare the cache alone. On this record the three runs
  also agree, at 6.6, 6.8 and 5.2 s.
- **The first version saved half as much.** A warm lint took 245 s, because
  every lookup resolved its path with `Path.resolve` (35 s of system calls)
  and re-digested text it had already seen (8 s). Each path is now resolved
  once per process, and a digest is reused while Python's cached hash and
  the length of the text are unchanged.
- **What a warm lint still spends** is mostly not scanning: rendering every
  view (about 175 thread-seconds), the logic core's facts and solves (about
  54), and reading documents (42). The view decision ([ADR-tmpar2ql](ADR-tmpar2ql.md)) is the next step;
  making the solve incremental is a separate question, not decided here.
- A pass that reads a file directly brings its scan back on every run. The
  passes not yet split (the link-target check, legacy spellings, wikilinks,
  the relation survey's statements) are the next candidates, by the same
  rule.
- `.luria/` is a directory luria owns in every record.
