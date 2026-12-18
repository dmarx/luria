---
status: 'Proposed'
title: 'Each file is scanned once into facts cached by its content, and a run rescans only the files that changed'
version: 1
tags:
- mechanism
date: '2026-12-18'
summary: >-
  Proposed. One scanner reads each file once and records what it says: its
  frontmatter, every code-shaped span with its line and context, its
  directives, links and headings. Every check reads those facts, and none
  reads the file again. The facts are what the file says, never whether it
  resolves, so they depend on the file alone. They are cached on disk, keyed
  by the file's content hash, the scanner's version and a digest of the
  config, and a run rescans only the files whose key changed. Resolution and
  every cross-document check run over the facts on every run. On nucleation
  a lint takes 6 minutes, about 110 thread-seconds of it rescanning prose that
  had not changed. Rejected: the in-process caches keyed on mtime (they
  persist nothing, and a fresh checkout resets every mtime), a database of
  relations (the relational checks are milliseconds already), caching
  findings (they depend on other documents) and committing the cache.
influenced_by:
- ADR-103
- ADR-092
- ADR-127
---

# ADR-tmp5xf5t: Each file is scanned once into facts cached by its content, and a run rescans only the files that changed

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

**One scanner, one pass per file.** A single function reads a file and
returns its facts:

- the frontmatter, parsed;
- every code-shaped span, with its line and what surrounds it: inside a
  URL, a code span, a fence, a directive, a link already written, or the
  `formerly:` block;
- every directive and annotation, with its line and scope;
- every link target and wikilink, and every heading and anchor;
- the shapes the repair rewrites, such as a code split across a line.

Every check reads these facts. None reads the file again. A check that needs
something the facts do not hold gets it added to the scanner, so there is
still one place that decides what a span is ([DP-004](../principles.d/DP-004.md)).

**The facts are what the file says, never whether it resolves.** Whether
`LIT-2658` names a document, whether a directive excuses anything, whether a
relation has its converse, all depend on other files. These are computed on
every run from every file's facts, and they are cheap: the measurements
above are milliseconds to a second. So a file's facts depend on its bytes
and the configuration alone, and can be reused when neither changed.

**The cache is keyed by content.** A file's key is the hash of its bytes, the
scanner's version and a digest of the configuration the scanner reads
(prefixes, aliases, remotes, the directive vocabulary). A change to the
configuration invalidates every entry. That is coarse, and correct.
`git ls-files -s` gives the blob hash of every unmodified tracked file
without reading it, but hashing the bytes is also acceptable: about 100 MB
is a fraction of a second.

**The cache is a view of the sources and never one itself** ([DP-002](../principles.d/DP-002.md)). It
lives under `.luria/cache/`, is ignored by git, and is safe to delete. A run
that finds no cache scans everything and writes it. CI restores it between
runs with the platform's cache, keyed by luria's version and the config
digest. A writer in the same process (`repair`, `link --fix`) updates the
entries for the files it wrote through `writes.generation()`, as the
in-process caches do now.

**A cached run must say exactly what a cold run says.** `--no-cache` scans
everything and touches no cache. The test suite runs lint warm and cold on
every example and compares the output byte for byte. Before adoption, the
same comparison is fired on nucleation ([DP-006](../principles.d/DP-006.md)).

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

- A cold run costs one scan of each file instead of several. A warm run on a
  pull request that touches k files scans k files. The speed-up has not been
  measured yet, and the first implementation reports both runs with
  `LURIA_TIMINGS`. If a warm lint on nucleation is not materially faster than
  today's cold one, the decision has not paid for itself and is reopened.
- The cross-document work and the logic core still run in full each time.
  On nucleation that leaves roughly the 25 s of CPU in facts and solves, and
  the view rendering the view decision ([ADR-tmpar2ql](ADR-tmpar2ql.md)) addresses. Making the solve
  incremental is a separate question, and is not decided here.
- The scanner's output is a contract. A check that reads a file directly
  instead of the facts brings the duplicate scan back. A test fails on any
  read of a source file's text outside the scanner and the writers.
- `.luria/` becomes a directory luria owns in every record. `luria init` adds
  it to `.gitignore`.
