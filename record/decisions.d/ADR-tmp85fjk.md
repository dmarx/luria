---
# Don't copy this file by hand — run `luria new adr`, which assigns the
# identity and fills in the fields a machine can compute. WHICH identity
# depends on the scheme's `allocate` mode: `filing` (the default) takes the
# next free number on the spot, `merge` mints a temporary code that
# `luria concretize` numbers where merges serialize (ADR-049). The kinds are the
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
# in `superseded_by: ADR-tmp85fjk` (a reference field: checked, resolved, an edge
# the index and the site render), and leave its body intact. A qualifying
# note for anything the field cannot say goes in `status_note:` — prose,
# like `summary:`, so a code in it is a citation. When the
# choice stands and only a REASON was wrong, correct this body in place and
# bump `version:` below — the rule objects to silent revision, not to editing.
status: 'Active'

# What the index shows in place of the code. Repeat it as the body's `# ADR-tmp85fjk:`
# heading — someone reading the file alone needs one — and `luria lint` checks
# that the two agree, because two copies of a string is a projection that drifts.
title: "luria serves write operations to an agent over MCP; reads stay with mantle's record server"

# Which revision of this decision's claim you are reading. Standard frontmatter
# for every scheme, and it moves rarely here: a decision that CHANGES is
# superseded by a new one, not edited. Bump it when the same choice is restated
# more broadly — scope widened, wording generalized — and say what changed in a
# `history:` entry. Shown in the index only when it is not 1.
version: 1

# Browsing categories, pushed down onto the decision itself. One is normal; more
# than one is fine. A tag not listed in tags.yaml still works.
tags:
- mechanism
- architecture

date: '2026-12-31'

# Optional. The issue(s) this decision came from: '#123'.

# Optional but wanted: the one-blob description the index table shows. Without
# it the table falls back to the title, which is usually too terse to browse by.
# Say what was decided AND what was rejected — the index is read far more often
# than the decision, and "why not the obvious thing" is what people come for.
# This field is prose, so it carries links like any other prose; the rest of the
# frontmatter is data and stays plain. (`origin:` on a principle is
# prose for the same reason — the generator renders it.)
summary: >-
  `luria mcp` serves luria's verbs that change the working tree to an agent over the Model Context Protocol (stdio), each the verb's one implementation, served rather than written again; searching and reading the record stay with mantle's record server ([MA-ADR-024](https://github.com/dmarx/mantle/blob/main/record/decisions.d/ADR-024.md)). The first slice is `source_of` (which binding writes a generated file and which passage, and which line of it, a given line comes from) and `edit_source` (replace text once in a record document or luria.yaml, refused in luria's own words when luria would refuse the result). Later slices: `new`, `link_fix`, `repair`, `lint` and `explain`. It never commits, pushes or opens a pull request, and refuses paths outside the repository. Rejected: the `mcp` SDK, writes in mantle's server, a CLI-only verb, and asking mantle for a provenance map before there is a second consumer of one.
---

# ADR-tmp85fjk: luria serves write operations to an agent over MCP; reads stay with mantle's record server

## Context

An agent working in a luria record reads it through mantle's record
server ([MA-ADR-024](https://github.com/dmarx/mantle/blob/main/record/decisions.d/ADR-024.md)), which answers with the site's own search and
queries. Writing is still done by hand: the agent opens files, greps for
the passage a line came from, and edits text the record then checks only
when `luria lint` runs.

The hand route fails in a particular place. Most of what an agent reads
first is generated: CLAUDE.md, the docs pages, the indexes. The working
agreement says never to edit those, and to edit the passages instead, but
nothing says which passage a given line comes from. Grep finds some of
them and misses others, because mantle rewrites every link target for the
generated file's directory, so the line and its source differ in exactly
the part an agent would search for. The owner asked for luria's write
operations to be put behind an MCP server, beside mantle's read server,
starting with this case: from a line of a generated file to the passage
that holds it, and an edit of that passage that luria checks.

What luria already had, and this reuses rather than rebuilds:
`Config.published` and `Config.publishes` (which views.yaml binding writes
a file), `stamps.MANTLE_RE` and `STAMP_RE` (luria's reading of a stamp),
`adr_index.parse_frontmatter`, `referents.path_of`, `writes.write_text`
(the one door for writes), the lint's per-document checks, the scheme
contract's `violations`, and `config.load(text=...)`, which loads a
configuration that is not on disk yet. Nothing in luria mapped a line of
a generated file to its source, edited a passage by text, or spoke any
protocol but the command line.

## Decision

**`luria mcp` serves luria's write operations over the Model Context
Protocol**, on stdin and stdout, to the record of the directory it is
started in (or `LURIA_ROOT`'s). Reads stay with mantle's record server.

- **Each tool is a luria verb, with one implementation.** The server is a
  thin adapter: a tool's `run` calls a function in `luria/` that the
  command line could call just as well ([DP-004](../principles.d/DP-004.md)). Nothing is written a
  second time for the protocol.
- **The first slice is two verbs.**
  - `source_of(path, line)`: for a file mantle generates, the binding that
    writes it (views.yaml, read through `Config.published`, or the stamp)
    and the source the line comes from. A composition, and each document
    of a `documents` binding, is walked from its root down `preface:` and
    `parts:` in mantle's order, and each heading and body is found in the
    file in turn, with link targets set aside. A line is placed on its
    passage's code, file and line; a heading on the passage's `title:`;
    the lines between a passage's own text and the next placed block on
    the query it names (views.yaml `queries.<name>`). Other layouts are
    not walked: a line is looked for by text in the record's documents and
    in luria.yaml, and placed only when exactly one source holds it, with
    the answer saying it was matched by text. A file nothing generates is
    its own source.
  - `edit_source(path, old, new)`: `old` must occur exactly once. The new
    text is checked before it is written: a record document by the lint's
    own per-document checks (`lint.check_document`, split out of
    `check_frontmatter` for this) and its scheme's contract
    (`contract.violations`); luria.yaml by loading it. A finding the edit
    introduces refuses it, in luria's message. A finding that was already
    there is reported and does not block an unrelated edit.
- **What `source_of` cannot place, it says.** It answers `resolved:
  false` with the reason: a line no passage holds as it stands (a
  generated file is rewritten on the default branch after the merge, so
  on a branch it can be stale), a line several sources hold, a blank line
  between blocks, a page laid out per term, a layout luria does not walk.
- **Boundaries.** The working tree only: nothing in the server commits,
  pushes, or opens a pull request, and its instructions say so. A path
  outside the repository is refused. A generated file is refused, with
  `source_of` named as the way to its source. A file luria cannot validate
  (views.yaml, which is mantle's to check, or a hand-kept page) is
  refused, so every write it makes is one luria has checked.
- **The transport is written here**, in `luria/mcp_protocol.py`: JSON-RPC
  2.0 over stdio for `initialize`, `ping`, `tools/list` and `tools/call`,
  with arguments checked against each tool's schema and an unknown one
  refused by name. It is mantle's `protocol.js` in Python, about 150 lines,
  and tested here.
- **Later slices**, each its own pull request and named here so that they
  are not re-decided: `new` (scaffold an entry, `luria new --draft`),
  `link_fix` (`luria link --fix`), `repair`, and `lint` with `explain`
  (`luria lint`, `--explain`). Each serves the existing command's function.

## Alternatives considered

- **The `mcp` Python SDK.** It works, but its server brings starlette,
  uvicorn, anyio, pydantic and httpx, an HTTP and async stack a stdio
  server never runs, into a package whose dependencies are a YAML parser,
  Fire and clingo. The subset a tools-only stdio server needs is small,
  and mantle made the same call for the same reason ([MA-ADR-024](https://github.com/dmarx/mantle/blob/main/record/decisions.d/ADR-024.md)).
- **Write tools in mantle's record server.** One server for the agent to
  register, but mantle's server answers from a published site, possibly
  one with no checkout behind it, and is JavaScript; luria's checks are
  Python. Writes there would either shell out to luria for every check or
  re-implement them, and the second is [DP-004](../principles.d/DP-004.md)'s failure. Reading what was
  published and changing what will be are also different trust levels, and
  separate servers let an agent's client grant them separately.
- **A command-line verb only** (`luria source-of`, `luria edit`). An agent
  can run a command, but it parses printed text and has no schema to tell
  it what a verb takes; a structured answer (`resolved`, `source.line`)
  is what lets it act on the result without guessing. The functions remain
  importable, so a command can be added over the same code when a person
  wants one.
- **Ask mantle for provenance: a map, written by `publish`, from each line
  to the passage it came from.** Exact for every layout, where matching
  text is exact only for the ones walked. Deferred, not rejected: mantle
  owns the layout, and a provenance sidecar is the better source once a
  second consumer wants it. Until then, walking the composition reads
  only the order of blocks mantle's composition layout guarantees, and
  every line of this repository's CLAUDE.md and `docs/cli.md` is placed by
  it.
- **Status quo: grep, then edit by hand.** It misses lines whose link
  targets mantle rewrote, and an edit is checked only at the next lint.

## Consequences

- An agent changes a generated line by asking `source_of`, then
  `edit_source` on what it names, and learns at once if luria refuses the
  result. `luria lint` still runs the checks that read the whole record;
  the answer says so.
- `lint.check_document` is now the one place a document's own frontmatter
  checks live, for the lint and for the edit.
- A new layout in mantle that luria should walk is a change to
  `luria/provenance.py`; until then its lines are matched by text and say
  so.
- **First application,** on this repository's own CLAUDE.md, 2026-12-31,
  over stdio in a scratch worktree: `source_of` placed line 34 (a working
  agreement) on [SEC-002](../passages.d/SEC-002.md) line 18; `edit_source` refused CLAUDE.md itself,
  wrote the change to [SEC-002](../passages.d/SEC-002.md), and refused a part renamed to a code that
  resolves to nothing, in the contract's words; mantle's publish with
  `--only bootloader` then wrote the changed line into CLAUDE.md. Every
  non-blank line of CLAUDE.md and `docs/cli.md` is placed by the layout.
  The devlog entry of the same day (`record/devlog.d/2026/12/31/230844.md`)
  has the run. `tests/test_mcp.py` covers the transport, both verbs on a
  controlled record, and `source_of` on this repository's CLAUDE.md.
