# luria/facts.py
"""The record as facts: what the logic core reasons over.

luria's graph decisions — converse pairs, invariants, the edges a chain
walks, reference checks, config consistency — are relational: joins,
transitive closure, "no such edge exists". They move to Answer Set
Programming rules evaluated by clingo, one subsystem at a time (the ADR on a
logic core in clingo). This module is the procedural half's first job:
reading the configuration and every document into facts the rules can join.

    luria facts            print every fact, one per line, as clingo text

Two families, both plain ground atoms whose arguments are strings (or, for a
position, an integer), so a code like `LIT-001` needs no mangling:

    scheme(S).                    every declared scheme
    ref(S, F).                    a reference field S declares…
    ref_target(S, F, T).          …each scheme its codes may name ("*": any)
    ref_converse(S, F, C).        …its declared converse
    ref_complete(S, F).           …this relation is written on both documents
    ref_derived(S, F).            …this side of its converse pair is computed
    ref_many(S, F). ref_required(S, F).
    ref_invariant(S, F, I).       …the field both ends must share a value in
    ref_label(S, F, L).           …what a view calls it
    chain(N, S). chain_relation(N, F, I). chain_sibling(N, F).
    chain_invariant(N, I).
    pattern(P).                   a named path pattern (`patterns:`); what it
                                  matches is derived, not a fact

    doc(C, S).                    every document, numbered or temporary
    status(C, W).                 its status word, without the note
    value(C, F, I, V).            every frontmatter value as the record reads
                                  it — derived fields included — one per list
                                  element, positioned (the `fields` table of
                                  `luria export`, from the same rows)
    ref_value(C, F, T).           each code a reference field holds, resolved
                                  through aliases; whether it lands on a
                                  document is the rules' business, not this
                                  module's
    holds(C, F, V).               each value of a field some invariant names,
                                  as a set member: stripped, and a derived
                                  alias read as the code it names — what two
                                  documents compare when a relation asserts
                                  they share a value (`members`)
    edge(C, R, T).                the typed graph `luria/edges.py` derives

    cites(N, C).                  node N's text cites document C: N is a
                                  document's code, or the path of a file
                                  that is not one — the reference scan's
                                  sites, one edge per pair, whatever the
                                  acknowledgements say about them
    role(N, R).                   node N is one of the files role R names

    head_value(S, F, C, X).       what document C of scheme S declared in a
                                  converse-paired field F at HEAD, as the
                                  text said it — the baseline the converse
                                  fixer reads change against. Absent with no
                                  repository or no commit.

The facts come in families, and a logic program names the ones it reads in
a `% facts:` line at its head, so a run builds only those: `schema` (what
`luria.yaml` declares), `documents` (`doc`, `status`, `ref_value`,
`holds`), `values` (`value`), `graph` (`edge`), `head` (`head_value`,
which costs a read of HEAD) and `citations` (`cites`, `role`, which cost
the reference scan). `luria facts` prints all of them. `value` and `holds`
say a field's `default` where the document leaves the field out.

Every fact comes through the record's own readers — `load_scheme`, the
compiled contract, `edges.graph` — never a second parse, for the reason
`luria export` gives (DP-4).
"""
from __future__ import annotations

import contextlib

import json
import threading
from collections.abc import Iterable, Iterator
from dataclasses import dataclass

import re
import subprocess
from pathlib import Path

from .adr_index import load_scheme, parse_frontmatter
from .config import current
from .contract import codes_of, for_scheme, values_of
from . import writes


FAMILIES = ("schema", "documents", "values", "graph", "head", "citations")

# Each family's predicates and their arities: the interface a record's own
# program reads (`logic:`, ADR-185), documented above and held here, where
# `logic_programs` checks a program against it and a test holds it to what
# `facts()` produces. Changing a predicate here changes what a record's
# programs can read, so it is a `### Breaking` changelog entry.
INTERFACE: dict[str, dict[str, int]] = {
    "schema": {"scheme": 1, "ref": 2, "ref_target": 3, "ref_converse": 3,
               "ref_complete": 2, "ref_derived": 2, "ref_many": 2,
               "ref_required": 2, "ref_invariant": 3, "ref_label": 3,
               "chain": 2, "chain_relation": 3, "chain_sibling": 2,
               "chain_invariant": 2, "pattern": 1},
    "documents": {"doc": 2, "status": 2, "holds": 3, "ref_value": 3},
    "values": {"value": 4},
    "graph": {"edge": 3},
    "head": {"head_value": 4},
    "citations": {"cites": 2, "role": 2},
}


@dataclass(frozen=True, order=True)
class Fact:
    """One ground atom: a predicate and its arguments, strings or ints."""
    predicate: str
    args: tuple[str | int, ...]

    def text(self) -> str:
        return f"{self.predicate}({', '.join(_term(a) for a in self.args)})."


def _term(value: str | int) -> str:
    if isinstance(value, int) and not isinstance(value, bool):
        return str(value)
    # A clingo string literal escapes exactly `\`, `"` and newlines.
    text = str(value).replace("\\", "\\\\").replace('"', '\\"')
    return '"' + text.replace("\n", "\\n") + '"'


def text(value) -> str:
    """One cell's worth of a frontmatter value. Scalars as they print; a
    mapping or a nested list as JSON, so nothing is dropped and nothing is
    guessed at. Shared with `luria export`, whose `fields` table these are."""
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(value, default=str, ensure_ascii=False)
    return str(value)


def field_rows(code: str, meta: dict) -> list[tuple[str, str, int, str]]:
    """(code, field, position, value) for every value in a frontmatter
    mapping: a list explodes into one row per element, a scalar is position
    0, and an absent value is no row."""
    rows: list[tuple[str, str, int, str]] = []
    for name, value in meta.items():
        if value is None:
            continue
        if isinstance(value, (list, tuple)):
            rows += [(code, name, i, text(v)) for i, v in enumerate(value)
                     if v is not None]
        else:
            rows.append((code, name, 0, text(value)))
    return rows


def members(raw) -> set[str]:
    """A frontmatter value as a set of members: a scalar is a set of one, so
    equality and intersection are the same test, and a derived alias and the
    code it names are one value (#219) — or two documents in one area would
    share nothing when one wrote `AREA-runtime` and the other `AREA-001`.

    The one definition: the invariant check compares these, and so do the
    rules, through `holds/3`."""
    if raw in (None, ""):
        return set()
    values = raw if isinstance(raw, list) else [raw]
    from .aliases import derived_code
    return {derived_code(str(v)) or str(v).strip()
            for v in values if v not in (None, "")}


def schema_facts(cfg=None) -> Iterator[Fact]:
    """What `luria.yaml` declares, as facts."""
    cfg = cfg or current()
    for prefix, scheme in cfg.schemes.items():
        yield Fact("scheme", (prefix,))
        for ref in scheme.references:
            yield Fact("ref", (prefix, ref.field))
            for target in ref.scheme:
                yield Fact("ref_target", (prefix, ref.field, target))
            if ref.converse:
                yield Fact("ref_converse", (prefix, ref.field, ref.converse))
            if ref.derived:
                yield Fact("ref_derived", (prefix, ref.field))
            if ref.complete:
                yield Fact("ref_complete", (prefix, ref.field))
            if ref.many:
                yield Fact("ref_many", (prefix, ref.field))
            if ref.required:
                yield Fact("ref_required", (prefix, ref.field))
            if ref.invariant:
                yield Fact("ref_invariant", (prefix, ref.field, ref.invariant))
            if ref.label:
                yield Fact("ref_label", (prefix, ref.field, ref.label))
        from .vocabulary_source import relation_facts
        yield from relation_facts(prefix, scheme)
    for name, chain in cfg.chains.items():
        yield Fact("chain", (name, chain.scheme))
        for i, field in enumerate(chain.relation):
            yield Fact("chain_relation", (name, field, i))
        if chain.sibling:
            yield Fact("chain_sibling", (name, chain.sibling))
        if chain.invariant:
            yield Fact("chain_invariant", (name, chain.invariant))
    for name in cfg.patterns:
        yield Fact("pattern", (name,))


def _invariant_fields(cfg) -> set[str]:
    """Every field some relation or chain asserts its documents share."""
    return ({ref.invariant for scheme in cfg.schemes.values()
             for ref in scheme.references if ref.invariant}
            | {c.invariant for c in cfg.chains.values() if c.invariant})


def as_read(contract, meta: dict) -> dict:
    """The frontmatter with each absent field's `default` filled in, as
    `Contract.reading` reads it: a field with a default is never absent
    (ADR-076). Read raw, a pattern over such a field missed exactly the
    documents that leave it out (#410). `luria export`'s `fields` table
    does not take this: it is what the document wrote."""
    defaults = {f.name: list(f.default) for f in contract.fields
                if f.default is not None
                and values_of(f, meta.get(f.name)) == []}
    return {**meta, **defaults} if defaults else meta


def document_facts(cfg=None, families: Iterable[str] = FAMILIES
                   ) -> Iterator[Fact]:
    """What every document says, as facts — the families asked for."""
    cfg = cfg or current()
    families = set(families)
    shared = _invariant_fields(cfg)
    if families & {"documents", "values"}:
        for prefix, scheme in cfg.schemes.items():
            contract = for_scheme(scheme)
            references = [f for f in contract.fields
                          if f.reference is not None]
            from .vocabulary_source import codes, typed
            sourced = typed(scheme)
            for adr in load_scheme(scheme):
                read = as_read(contract, adr.meta)
                if "values" in families:
                    for code, field, i, value in field_rows(adr.code, read):
                        yield Fact("value", (code, field, i, value))
                if "documents" not in families:
                    continue
                yield Fact("doc", (adr.code, prefix))
                yield Fact("status", (adr.code, adr.status_value))
                for field in shared:
                    for member in members(read.get(field)):
                        yield Fact("holds", (adr.code, field, member))
                for field in references:
                    for target in codes_of(field, adr.meta.get(field.name)):
                        yield Fact("ref_value", (adr.code, field.name, target))
                for v in sourced:
                    for target in codes(v, adr.meta.get(v.field)):
                        yield Fact("ref_value", (adr.code, v.field, target))
    if "graph" in families:
        from . import edges
        for edge in edges.graph().edges:
            yield Fact("edge", (edge.source, edge.relation, edge.target))


def citation_facts(cfg=None) -> Iterator[Fact]:
    """`cites` and `role`: what each scanned file's text cites, by the
    reference scan (`ref_status.scan`), and which files each role names.
    A node is a document's code when the file is one, else its path."""
    from . import ref_status
    cfg = cfg or current()
    own = {d.path: d.code for d in ref_status.load_docs().values()}

    def node(path: Path) -> str:
        return own.get(path) or cfg.rel(path)
    for code, sites in ref_status.scan().cited.items():
        for site in sites:
            # A `mention-ok` says the code is named here, not cited.
            ann = site.excused_by
            if ann is not None and ann.kind == ref_status.MENTION_DIRECTIVE:
                continue
            yield Fact("cites", (node(site.path), code))
    for name, paths in cfg.role_files().items():
        for path in paths:
            yield Fact("role", (node(path), name))


def listed(value) -> list[str]:
    """Codes from a raw frontmatter value, list or scalar. Deliberately not
    contract-resolved: HEAD's config is not necessarily this one's, and all
    that is wanted from the baseline is what the text said."""
    if value is None:
        return []
    if isinstance(value, list):
        return [str(v).strip() for v in value]
    return [str(value).strip()]


def _paired_fields(cfg) -> dict[str, set[str]]:
    """Per scheme, the fields a declared converse pair reads on that side:
    the field on its own scheme, the converse on each scheme it names."""
    out: dict[str, set[str]] = {}
    for prefix, scheme in cfg.schemes.items():
        for ref in scheme.references:
            if not ref.converse:
                continue
            out.setdefault(prefix, set()).add(ref.field)
            for far in ref.scheme:
                if far in cfg.schemes:
                    out.setdefault(far, set()).add(ref.converse)
    return out


def _git(args: list[str], root: Path, **kwargs) -> subprocess.CompletedProcess | None:
    """Run git, or None when there is no git to run. A machine without git
    has no repository as far as luria can tell, and the record reads exactly
    as it does outside one: no baseline, nothing committed to compare."""
    try:
        return subprocess.run(["git", *args], cwd=root, capture_output=True,
                              **kwargs)
    except OSError:
        return None


def _blobs(root: Path, revs: list[str]) -> dict[str, str]:
    """The text of each `HEAD:path`, through one `git cat-file --batch`
    rather than a process per file — on a corpus of a few thousand
    documents, the difference between two seconds and a tenth of one."""
    if not revs:
        return {}
    done = _git(["cat-file", "--batch"], root,
                input="".join(r + "\n" for r in revs).encode())
    if done is None:
        return {}
    out, data, at = {}, done.stdout, 0
    for rev in revs:
        end = data.index(b"\n", at)
        header = data[at:end].split()
        at = end + 1
        if len(header) != 3:          # "<rev> missing", or worse
            continue
        size = int(header[2])
        out[rev] = data[at:at + size].decode("utf-8", errors="replace")
        at += size + 1
    return out


def head_facts(cfg=None) -> list[Fact]:
    """What each document declared at HEAD in the fields a converse pair
    reads. Narrowed with `git grep`, because the answer only depends on
    documents that declared such a field, which is a handful of a corpus.

    No baseline at all — no repository, or no commit yet — is no facts, not
    a partial set: the fixer reads that as "nothing changed"."""
    cfg = cfg or current()
    found: list[tuple[str, set[str], str]] = []
    for prefix, fields in sorted(_paired_fields(cfg).items()):
        listed_at = _git(["grep", "-l", "-E",
                          f"^({'|'.join(sorted(re.escape(f) for f in fields))}):",
                          "HEAD", "--", str(cfg.schemes[prefix].dir)],
                         cfg.root, text=True)
        # 1 is "no matches", which is an answer; no git at all is none.
        if listed_at is None or listed_at.returncode > 1:
            return []
        found += [(prefix, fields, line.partition(":")[2])
                  for line in listed_at.stdout.splitlines()]
    texts = _blobs(cfg.root, [f"HEAD:{rel}" for _, _, rel in found])
    out: list[Fact] = []
    for prefix, fields, rel in found:
        text = texts.get(f"HEAD:{rel}")
        if text is None:
            continue
        meta = parse_frontmatter(text)[0]
        for field in fields:
            for code in listed(meta.get(field)):
                out.append(Fact("head_value",
                                (prefix, field, Path(rel).stem, code)))
    return out


_git_dirs: dict[Path, tuple[Path, Path] | None] = {}


def _git_dir(root: Path) -> tuple[Path, Path] | None:
    """The repository's git directory and its common directory (they differ
    in a linked worktree), asked of git once per root; None outside a
    repository — asked again once a `.git` appears at the root, since a
    record can be put under git while one process is reading it."""
    if root not in _git_dirs or (_git_dirs[root] is None
                                 and (root / ".git").exists()):
        done = _git(["rev-parse", "--absolute-git-dir", "--git-common-dir"],
                    root, text=True)
        if done is None:
            _git_dirs[root] = None
            return None
        lines = done.stdout.split()
        _git_dirs[root] = None if done.returncode or len(lines) != 2 else (
            Path(lines[0]), (root / lines[1]).resolve()
            if not Path(lines[1]).is_absolute() else Path(lines[1]))
    return _git_dirs[root]


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def _head(cfg) -> tuple:
    """What says HEAD has moved, without a process per ask: the `HEAD` file
    itself (a checkout rewrites it), the commit its ref names when the ref
    is loose (a commit rewrites that), and `packed-refs`, where a packed ref
    lives. Contents rather than mtimes, so two commits inside one tick of a
    coarse clock still read as two. Asked on every read of the facts, so it
    has to cost a few small reads, not a `git rev-parse` each time."""
    dirs = _git_dir(cfg.root)
    if dirs is None:
        return ()
    git_dir, common = dirs
    head = _read(git_dir / "HEAD")
    ref = head.removeprefix("ref: ") if head.startswith("ref: ") else ""
    packed = common / "packed-refs"
    try:
        st = packed.stat()
        packed_stamp = (st.st_mtime_ns, st.st_size)
    except OSError:
        packed_stamp = ()
    return (head, _read(common / ref) if ref else "", packed_stamp)


# Set while a caller holds the tree still (`steady`): the fingerprint taken
# first in the block answers for the rest of it, by config.
_STEADY: dict | None = None


@contextlib.contextmanager
def steady():
    """Promise that no source changes outside this process inside the block.

    A pass over the views asks for the facts once per page, and each ask
    stats every document to learn that nothing moved: 14,000 `stat`s, 130
    times, on nucleation. Inside the block the first fingerprint stands.
    An edit this process makes is still seen, through
    `writes.generation()`. Nests: only the outermost block counts."""
    global _STEADY
    outer = _STEADY is not None
    if not outer:
        _STEADY = {}
    try:
        yield
    finally:
        if not outer:
            _STEADY = None


def fingerprint(cfg=None) -> tuple:
    """What the facts depend on, cheaply: the commit HEAD names, and every
    document's path, mtime and size. Listing the scheme directories is a few
    hundred `stat`s; reading the documents is what costs, and this is what
    says whether to."""
    cfg = cfg or current()
    held = _STEADY
    if held is not None:
        if (hit := held.get(id(cfg))) is not None and hit[0] is cfg:
            return hit[1]
        printed = _fingerprint(cfg)
        held[id(cfg)] = (cfg, printed)
        return printed
    return _fingerprint(cfg)


def _fingerprint(cfg) -> tuple:
    out = [("HEAD", repr(_head(cfg)), 0)]
    for scheme in cfg.schemes.values():
        for path in [*scheme.documents().values(),
                     *scheme.temp_documents().values()]:
            st = path.stat()
            out.append((str(path), st.st_mtime_ns, st.st_size))
    return tuple(sorted(out))


# One run asks for the facts many times — every relation a chain or a check
# reads — and a fixer may write documents between asks. So the facts are
# kept against the config they were read under (held, so its identity cannot
# be reused), the fingerprint of the documents, and `writes.generation()` —
# bumped by every write this process makes to a document, so a rewrite that
# keeps size and mtime is still seen; any of them changing reads them again. Kept per set of families, and built under a lock: the render
# pool asks from several threads at once, and without it each built its own
# copy, every one slower for contending with the rest.
_memo: dict = {"cfg": None, "print": None, "facts": {}}
_lock = threading.Lock()


def facts(cfg=None, families: Iterable[str] = FAMILIES) -> list[Fact]:
    """The record's facts in the families asked for (all, by default),
    sorted, without repeats."""
    cfg = cfg or current()
    wanted = frozenset(families)
    if unknown := wanted - set(FAMILIES):
        raise ValueError(f"no fact family {', '.join(sorted(unknown))} "
                         f"(have: {', '.join(FAMILIES)})")
    with _lock:
        # The fingerprint catches an edit made by anything outside this
        # process; the write generation catches one made inside it, which a
        # clock too coarse to move the mtime would otherwise hide.
        stamp = (writes.generation(), fingerprint(cfg))
        if _memo["cfg"] is not cfg or _memo["print"] != stamp:
            _memo.update(cfg=cfg, print=stamp, facts={})
        # Each family once, whatever combination asks: one lint asked twenty
        # times in a dozen combinations, and computed each family anew for each.
        families = _memo["facts"]
        for family in wanted - set(families) - {"citations"}:
            from .timing import timed
            with timed("facts " + family) as t:
                if family == "schema":
                    families[family] = set(schema_facts(cfg))
                elif family == "head":
                    families[family] = set(head_facts(cfg))
                else:
                    families[family] = set(document_facts(cfg, {family}))
                t["note"] = f"{len(families[family])} facts"
        combined = _memo.setdefault("combined", {})
        if _memo.get("combined_for") is not families:
            combined.clear()
            _memo["combined_for"] = families
        if wanted not in combined:
            combined[wanted] = sorted(set().union(*(families[f] for f in wanted if f != "citations")))
        held = combined[wanted]
    if "citations" not in wanted:
        return held
    # Not kept with the rest: they read every scanned file, which the
    # fingerprint above does not stat, and the scan keeps its own cache
    # keyed on exactly those files (`ref_status.scan`).
    from . import read_pass
    cited = read_pass.shared(("citation_facts", str(cfg.root)), lambda: frozenset(citation_facts(cfg)),
                             every_write=True)
    # One list while both halves are the same objects: `logic.derive` keys
    # on the list's identity, and a fresh one each call solved every program
    # that reads citations again. Outside a pass `cited` is new each call.
    with _lock:
        hit = _memo.setdefault("cited", {}).get(wanted)
        if hit is None or hit[0] is not held or hit[1] is not cited:
            hit = (held, cited, sorted(set(held) | cited))
            _memo["cited"][wanted] = hit
    return hit[2]


def program(found: Iterable[Fact]) -> str:
    """Facts as clingo program text, one per line."""
    return "".join(f.text() + "\n" for f in found)


def run(*predicates: str) -> None:
    """Print the record as clingo facts, one per line.

    With predicate names (`luria facts doc edge`), only those. The output is
    a program clingo reads as it stands, so the record can be queried without
    luria: `luria facts > record.lp` and add rules of your own."""
    found = facts()
    if predicates:
        wanted = set(predicates)
        found = [f for f in found if f.predicate in wanted]
    print(program(found), end="")
