#!/usr/bin/env python3
"""Report references that don't hold up, and the annotations that excuse them.

This is a library: `luria lint` prints its summary as warnings and
`luria reports` writes the full detail as markdown (ADR-030). The standalone
console report survives for the odd interactive dig:

    python -m luria.ref_status            # grouped report, 5 sites per document
    python -m luria.ref_status --all      # every site

Two ways a reference fails to mean what it says. It can point at a document
that is no longer in force — the original subject of this module — or it can
point at **no document at all**: a typo, a number carried over from another
project, a decision that was renumbered. Both are reported here; neither fails
a build (ADR-035).

A reference to another document reads as "this is why things are the way they
are". That claim is only true while the referenced document is in force. A
`Deferred` ADR cited from live plugin code, or a `Proposed` one cited as settled
architecture, is the same class of drift ADR-003 found in the status field
itself — except nothing was looking for it.

These are **warnings, not errors**. Citing a retired document is often exactly
right: a `Rejected` ADR exists to be pointed at, and a `Superseded` one is the
history its successor refers back to. What's wrong is doing it *unknowingly*.

Acknowledging a deliberate reference
------------------------------------
Write the reference scheme's full code, never a bare number, inside a comment:

    <!-- inactive-ok: ADR-012 — the decision this ADR replaced -->
    // inactive-ok: ADR-028 — proposed, but this is what shipped
    # inactive-ok: ADR-012 — a YAML comment, for a site in the frontmatter

`inactive-ok:` is **line-scoped**: it covers its own line and the line below, so
it can sit above the sentence it excuses — or above the frontmatter field
(`superseded_by:` naming a document that was itself later retired) that is the
site. `inactive-ok-file:` is
**document-scoped** and covers the whole file:

    <!-- inactive-ok-file: ADR-012, ADR-020 — this page is supersession history -->

Both are counted, never silent: the report says how many references an
annotation suppressed, and flags annotations that no longer apply (the document
went Active, or the reference they excused is gone).

Reference schemes
-----------------
`SCHEMES` maps a code prefix to how its documents are found and what "in force"
means for them. ADRs are the only scheme this repo has, but nothing above this
line is ADR-specific — the annotation vocabulary says `inactive-ok`, not
`adr-ok`, and takes a prefixed code, so a second scheme (an RFC directory, a
spec index) is a `Scheme` entry rather than a fork of this file.

Scope: the docs that state current guidance, plus the code. The dated records —
`CHANGELOG.md`, the fragment directories it is collected from, and every journal
(entries and books alike) — are excluded: "ADR-NNN landed" in a July entry is a
true statement about July, and would be permanent, unactionable noise.
`Config.is_historical` is the one place that decides this. A document citing
itself is excluded for the same reason (every ADR's own title names it).
"""

from __future__ import annotations

from bisect import bisect_right
import datetime as dt
from itertools import accumulate
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from . import adr_index as builder
from . import directives, doc_refs, remotes, fact_cache
from .config import TEMP_TAIL, current, is_temp_tail

DEFAULT_SITES = 5


_NOT_NEWLINE = re.compile(r"[^\n]")


def _blank(text: str, spans: list[tuple[int, int]]) -> str:
    chars = list(text)
    for start, end in spans:
        start, end = max(0, start), min(len(chars), end)
        if start < end:
            chars[start:end] = _NOT_NEWLINE.sub(" ", "".join(chars[start:end]))
    return "".join(chars)


def _rel(path: Path) -> str:
    """Repo-relative when it can be; absolute otherwise (test fixtures)."""
    return current().rel(path)


# ── Reference schemes ────────────────────────────────────────────────────


@dataclass(frozen=True)
class Doc:
    """A referable document: its code, its status, whether that's in force,
    and whether a citation may lean on it.

    `citable` is `active` or a status the scheme lists under `also_citable`:
    settled without being replaced. The citation check reads `citable`;
    anything asking "in force?" reads `active`."""
    code: str
    status: str
    title: str
    path: Path
    active: bool
    citable: bool


def _load_scheme(scheme) -> dict[str, Doc]:
    """Every document in one scheme's directory, with its status.

    Frontmatter-with-a-`status:` is the only contract a scheme has to meet, so
    a second scheme is a directory and a prefix — not a code change (ADR-006).

    Merge-allocated documents (ADR-049) are loaded alongside the numbered
    ones. Reading the directory by number skipped them, and a document the
    checker holds no record of reads as a code that names nothing — so a
    `Proposed` decision could be cited as settled and nothing said so until
    `luria concretize` gave it a number, on `main`, in a file nobody had
    touched (#203). Its status was in its frontmatter the whole time."""
    docs: dict[str, Doc] = {}
    for doc in builder.load_scheme(scheme):
        status = doc.status_value
        docs[doc.code] = Doc(doc.code, status, doc.title, doc.path,
                             status == scheme.active,
                             status == scheme.active
                             or status in scheme.also_citable)
    return docs


def schemes() -> dict:
    return current().schemes


def load_docs() -> dict[str, Doc]:
    out: dict[str, Doc] = {}
    for scheme in schemes().values():
        out.update(_load_scheme(scheme))
    return out


# ── Annotations ──────────────────────────────────────────────────────────

# Full codes only — a bare number is rejected. It reads as an ADR here and as
# something else in the next repo that borrows this; requiring the prefix is
# what lets one vocabulary serve more than one reference scheme.
CODE_RE = re.compile(rf"\b([A-Za-z]{{2,10}})-(\d{{1,4}}|{TEMP_TAIL})\b")
BARE_NUMBER_RE = re.compile(r"(?<![\w-])\d{1,4}(?![\w-])")
URL_RE = re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s<>)\]\"']+", re.IGNORECASE)
DIRECTIVE = "inactive-ok"
# The mirror-image acknowledgement: this code names nothing here *on purpose*.
# A fixture number in a test, or another project's decision cited as history.
DANGLING_DIRECTIVE = "unresolved-ok"
# The third kind, and the one that asserts nothing about the record: this code
# is NAMED, not cited (ADR-105). A specimen quoted as evidence, prose about a
# code's literal spelling, a demonstration of a moved address. The other two
# retire when the state they claim stops holding, which is right for them; this
# one must survive that, because its claim was never about state.
MENTION_DIRECTIVE = "mention-ok"
# A reported pattern's acknowledgement (`pattern_report`). Not this scan's to
# judge, but a code it names is named, not cited, like every directive
# above: read as a citation it would keep alive the match it answers for.
PATTERN_DIRECTIVE = "pattern-ok"


def _codes(spec: str) -> tuple[set[str], str]:
    """The document codes an annotation names, and the text with them removed.

    Composed codes come out first and whole: a remote's `DP-004` is that
    remote's principle, and reading the tail out of the middle of the composed
    code would have the validator check the wrong project (ADR-016)."""
    codes: set[str] = set()
    refs = remotes.references(spec)
    for ref in refs:
        codes.add(ref.composed)
    for ref in sorted(refs, key=lambda r: r.start, reverse=True):
        spec = spec[:ref.start] + " " * (ref.end - ref.start) + spec[ref.end:]
    codes |= {f"{p.upper()}-{n}" if is_temp_tail(n) else f"{p.upper()}-{int(n):03d}"
              for p, n in CODE_RE.findall(spec)}
    return codes, spec


def _exists(code: str, known: set[str]) -> bool:
    """Whether a code names something. A composed one asks the remote —
    parsed by the remote's own delimiter and tail shape, not by assuming a
    hyphen (ADR-024)."""
    parsed = remotes.parse_code(code)
    if parsed is not None:
        remote, tail = parsed
        return bool(remotes.link(remote, tail))
    return code in known


@dataclass(frozen=True)
class Annotation:
    directive: directives.Directive
    codes: frozenset[str]
    problem: str | None = None        # malformed: what's wrong with it
    kind: str = DIRECTIVE             # which vocabulary word wrote it

    def __str__(self) -> str:
        return f"{_rel(self.directive.path)}:{self.directive.line}"

    @property
    def scope(self) -> str:
        return self.directive.scope

    def covers(self, line: int) -> bool:
        return self.directive.covers(line)


def annotations(path: Path, text: str, known: set[str],
                directive: str = DIRECTIVE) -> list[Annotation]:
    """Every annotation of one kind in `path`, malformed ones included — they
    are reported rather than dropped, because an annotation that silently does
    nothing is worse than no annotation.

    The two kinds share every rule but one, and it is inverted: `inactive-ok`
    must name a document that exists (else it excuses nothing), while
    `unresolved-ok` must name one that doesn't (else there is nothing to
    excuse). Same check, opposite sign."""
    return _judge(_specs(directives.find(path, text, {directive})), known,
                  directive)


def _specs(found: list[directives.Directive]
           ) -> list[tuple[directives.Directive, frozenset[str], str]]:
    """Each directive with the codes it names and what is left of its
    arguments: what the file says, before anything is resolved."""
    out = []
    for d in found:
        codes, spec = _codes(" ".join(d.args))
        out.append((d, frozenset(codes), spec))
    return out


def _judge(specs, known: set[str], directive: str) -> list[Annotation]:
    resolvable = directive != DANGLING_DIRECTIVE
    mention = directive == MENTION_DIRECTIVE
    found = []
    for d, codes, spec in specs:
        problem = None
        if not codes:
            problem = "names no document code"
        elif BARE_NUMBER_RE.search(CODE_RE.sub("", spec)):
            example = f"{next(iter(schemes()), 'ADR')}-012"
            problem = f"has a bare number — write the full code (e.g. {example})"
        elif mention:
            # Named, not cited: whether the document exists or is in force is a
            # fact about the record, and this annotation claims neither. It
            # still has to name a code, which the two checks above enforce.
            pass
        elif resolvable and (unknown := sorted(
                c for c in codes if not _exists(c, known))):
            problem = f"names unknown document(s): {', '.join(unknown)}"
        elif not resolvable and (real := sorted(
                c for c in codes if _exists(c, known))):
            problem = f"names {', '.join(real)}, which does resolve here"
        found.append(Annotation(d, codes, problem, directive))
    return found


# ── Scanning ─────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Citation:
    path: Path
    line: int
    code: str
    excused_by: Annotation | None = field(default=None, compare=False)

    def __str__(self) -> str:
        return f"{_rel(self.path)}:{self.line}"


@dataclass
class Scan:
    cited: dict[str, list[Citation]] = field(default_factory=dict)
    # Codes cited that name no document here. Kept rather than dropped: a
    # reference that resolves to nothing is a silent no-op, and a tool that
    # refuses without saying so teaches nobody (DP-1).
    dangling: dict[str, list[Citation]] = field(default_factory=dict)
    annotations: list[Annotation] = field(default_factory=list)
    # Files that opt out of reference checking wholesale (`unlinted-file:`,
    # #37). Counted, never hidden: the blanket exemption is the one
    # suppression a report can't converge past, so it has to stay visible.
    unlinted: list[Path] = field(default_factory=list)

    # Decided by `luria/logic/acknowledgements.lp`, keyed by each
    # annotation's position in `annotations`: whether it answers for any
    # site, and what a malformed one left unanswered (code → sites).
    unused: frozenset[int] = frozenset()
    lost: dict[int, dict[str, int]] = field(default_factory=dict)

    def _index(self, ann: Annotation) -> int:
        return next(i for i, a in enumerate(self.annotations) if a is ann)

    def used(self, ann: Annotation) -> bool:
        """Whether this annotation is still doing its job.

        For the two state-asserting kinds that means it suppressed a finding,
        so each falls out of use exactly when the state it claims stops
        holding — which is how they retire. A `mention-ok` is used when the
        code it names is cited in its scope at all, in either pool, whatever
        the document's state: its claim is about the text, and rotting it on a
        status change is the failure it exists to prevent (ADR-105)."""
        return not ann.problem and self._index(ann) not in self.unused


def scanned_files() -> list[Path]:
    """Current-guidance docs + code. Order is stable so the report is."""
    cfg = current()
    docs = [p for p in doc_refs.doc_files()
            if not cfg.is_historical(p) and not cfg.is_template(p)]
    code: list[Path] = []
    for pattern in cfg.code_globs:
        code += [p for p in cfg.root.glob(pattern) if p.is_file()]
    # A role's files are read for what they cite whether or not the code
    # globs name them: a pattern standing on them would otherwise see no
    # citation, and an edge that was never read looks exactly like one
    # that is not there (DP-015).
    seen = set(docs) | set(code)
    extra = {p for paths in cfg.role_files().values() for p in paths
             if p not in seen and not cfg.is_historical(p)}
    return docs + sorted(set(code)) + sorted(extra)


# The scan of the whole corpus, with the fingerprint it was taken at:
# ((path, mtime_ns, size) per scanned file) → Scan. One `luria lint` calls
# `scan()` 36 times and 18 of those pass no arguments — identical full-corpus
# scans, fanned out through `reports.outputs` and `adr_pending.pending`, each
# re-reading and re-regexing every file in the record (#265).
#
# Keyed on a stat fingerprint rather than on content, because unlike the
# directive scans this one opens the files itself — there is no text handed in
# to key on. That makes it the same bargain `_LISTING_CACHE` and
# `_DOCUMENT_CACHE` take, and it has to be: `repair`, `field_edit` and
# `migrate` rewrite documents mid-run and read them back, so the entry must
# expire when a writer moves an mtime. The fingerprint covers the whole set, so
# a document appearing or disappearing is a different corpus too.
#
# The `Scan` is shared, not copied, as `_LISTING_CACHE` shares its dicts. No
# caller mutates one — every use reads `cited`, `dangling`, `annotations` and
# `unlinted` — and sharing is what keeps `Scan.used`'s identity comparison
# meaningful across callers. Copying would cost more than the scan it saves.
_SCAN_CACHE: dict[tuple, Scan] = {}


def forget_scan() -> None:
    """Drop the corpus scan — for a writer that outruns mtime resolution, and
    for tests that count how often the corpus is scanned."""
    _SCAN_CACHE.clear()


def _fingerprint() -> tuple:
    out = []
    for path in scanned_files():
        try:
            st = path.stat()
            out.append((str(path), st.st_mtime_ns, st.st_size))
        except OSError:
            out.append((str(path), 0, 0))
    return tuple(out)


def scan(files: list[Path] | None = None, docs: dict[str, Doc] | None = None) -> Scan:
    """Every citation and every annotation — see `_scan`.

    The no-argument call, which asks about the whole record, is served from a
    cache keyed on the corpus's stat fingerprint. A call that names its own
    `files` or `docs` is asking about a corpus the fingerprint does not
    describe, so it is computed every time.

    The returned `Scan` is shared between callers and must be treated as
    read-only."""
    if files is not None or docs is not None:
        return _scan(files, docs)
    key = _fingerprint()
    hit = _SCAN_CACHE.get(key)
    if hit is None:
        # Kept between processes too: `luria lint` and `luria index
        # --verify` each scan the whole record, and the second reads what
        # the first computed (`fact_cache.corpus_memo`).
        hit = fact_cache.corpus_memo("scan", "corpus", _inputs(),
                                     lambda: _scan(None, None))
        _SCAN_CACHE[key] = hit
    return hit


def _today() -> dt.date:
    return dt.date.today()


def _inputs() -> str:
    """A digest of everything the whole-record scan reads, beyond the
    config and luria that the cache's namespace already holds: each scanned
    file's path and text, each scheme document's path and text (whether a
    code resolves, and whether it is citable, is read from them), and the
    day, which decides whether a directive has expired."""
    cfg = current()
    paths = set(scanned_files())
    for scheme in cfg.schemes.values():
        paths.update(scheme.documents().values())
        paths.update(scheme.temp_documents().values())
    parts = [_today().isoformat()]
    for path in sorted(paths, key=str):
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            text = "\0unreadable"
        parts += [str(cfg.rel(path)), fact_cache.digest_of(text)]
    return fact_cache.digest_of(*parts)


def _scan(files: list[Path] | None = None, docs: dict[str, Doc] | None = None) -> Scan:
    """Every citation and every annotation, with each citation pointing at the
    annotation that excuses it (if any).

    Deliberately unmasked, unlike the link lint: a reference in a code comment
    or inside a fenced block is still a claim about why the code is the way it
    is, which is the thing being checked."""
    docs = load_docs() if docs is None else docs
    known = set(docs)
    own = {doc.path: doc.code for doc in docs.values()}
    result = Scan()
    sites: list[tuple[Path, int, str]] = []
    today = _today()
    for path in files if files is not None else scanned_files():
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        facts = fact_cache.memo("citations", path, text,
                                lambda t, path=path: _file_facts(path, t))
        if any(not d.expired(today) for d in facts.unlinted):
            result.unlinted.append(path)
            continue
        for kind in (DIRECTIVE, DANGLING_DIRECTIVE, MENTION_DIRECTIVE):
            live = [spec for spec in facts.directives[kind]
                    if not spec[0].expired(today)]
            result.annotations += _judge(live, known, kind)
        sites += [(path, line, composed) for line, composed, remote, tail
                  in facts.remote if not remotes.link(remote, tail)]
        sites += [(path, line, code) for line, code in facts.local
                  if own.get(path) != code]
    _acknowledge(result, sites, docs)
    for pool in (result.cited, result.dangling):
        for sites in pool.values():
            sites.sort(key=lambda c: (str(c.path), c.line))
    return result


@dataclass(frozen=True)
class FileFacts:
    """What one file says about citations, before anything is resolved: the
    citation scan's fact (ADR-162)."""
    # The file-scoped `unlinted-file:` directives it holds. Whether one
    # exempts the file depends on the day, since it may have expired.
    unlinted: list
    # directive kind → (directive, codes it names, rest of its arguments),
    # expired ones included: expiry depends on the day, not the file.
    directives: dict[str, list]
    # (line, composed code, remote, tail) for each foreign code.
    remote: list[tuple[int, str, str, str]]
    # (line, code) for each local code, one per line, in line order.
    local: list[tuple[int, str]]


def _file_facts(path: Path, text: str) -> FileFacts:
    """Every citation and annotation `path` holds. Reads nothing but the text
    and the config."""
    every = directives._parse(path, text)
    unlinted = [d for d in every
                if d.name == doc_refs.UNLINTED and d.scope == directives.FILE]
    found = {kind: _specs([d for d in every if d.name == kind])
             for kind in (DIRECTIVE, DANGLING_DIRECTIVE, MENTION_DIRECTIVE)}
    # Naming a code in a directive is not citing it — true of a live
    # annotation and of an example of one alike, which is why this matches
    # the *shape* rather than the parsed directives. Without it an
    # annotation excuses itself and could never go stale, and documenting
    # the syntax would inflate the report.
    text = _blank(text, directives.shaped_spans(
        text, {DIRECTIVE, DANGLING_DIRECTIVE, MENTION_DIRECTIVE,
               PATTERN_DIRECTIVE, remotes.URL_OK}))
    # A code inside a URL is part of an address, not a citation. Linking
    # out to another project's ADR-013 is the *correct* way to name a
    # foreign document (ADR-009), and counting it as a local reference
    # would report every such link as dangling.
    text = _blank(text, [m.span() for m in URL_RE.finditer(text)])
    # A `formerly:` entry names an address this document used to answer
    # to — a code that resolves to nothing precisely BECAUSE the alias
    # exists. Counting it made `luria migrate` hand back two fresh
    # "resolves to no document" warnings for a two-document move, every
    # time, pointing at the two files the migration had just written.
    text = _blank(text, [m.span() for m in
                         doc_refs.FORMERLY_RE.finditer(text)])
    # A chain's relation fields name this document's place in a line.
    # The step it extends is superseded by construction, so reading the
    # field as a citation would report one finding per retired step in
    # every chain, at the field whose job is to name it (#171).
    from . import relations as _relations
    text = _blank(text, _relations.relation_spans(path, text))
    # `LU-ADR-013` names the remote's decision 13, not this project's.
    # Blanking the composed span is what stops the local scheme pattern
    # reading a foreign code out of the middle of it (ADR-016) — but a
    # foreign code that resolves to nothing is still a dangling reference,
    # so it is recorded on the way past rather than dropped.
    remote: list[tuple[int, str, str, str]] = []
    if current().remotes:
        spans = []
        for ref in remotes.references(text):
            spans.append((ref.start, ref.end))
            remote.append((text.count("\n", 0, ref.start) + 1, ref.composed,
                           ref.remote, ref.tail))
        text = _blank(text, spans)
    # One site per line: citing the same document twice in a sentence
    # is one place to look, not two. Matched over the whole text and
    # filed by line, rather than line by line: no code spans a line
    # break, and a file holds far more lines than codes. Line ends are
    # `splitlines`', so a numbered line is the one an editor shows.
    ends = list(accumulate(map(len, text.splitlines(keepends=True))))
    by_line: dict[int, set[str]] = {}
    for scheme in schemes().values():
        # Both patterns open with the prefix, so a text without it has
        # nothing for this scheme.
        if (scheme.prefix not in text
                and re.escape(scheme.prefix) == scheme.prefix):
            continue
        for m in scheme.pattern.finditer(text):
            by_line.setdefault(bisect_right(ends, m.start()) + 1,
                               set()).add(scheme.code(m.group("num")))
        for m in scheme.temp_pattern.finditer(text):
            by_line.setdefault(bisect_right(ends, m.start()) + 1,
                               set()).add(f"{scheme.prefix}-{m.group('tail')}")
    local = [(line_no, code) for line_no in sorted(by_line)
             for code in sorted(by_line[line_no])]
    return FileFacts(unlinted, found, remote, local)


def _acknowledge(result: Scan, sites: list[tuple[Path, int, str]],
                 docs: dict[str, Doc]) -> None:
    """File every site under `cited` or `dangling`, with the annotation that
    answers for it, and record which annotations answer for nothing.

    Who answers is decided by `luria/logic/acknowledgements.lp`: the first
    well-formed annotation in the file that names the code, governs the
    line and claims the site's state — `unresolved-ok` for a code naming
    nothing here, `inactive-ok` for a retired document — and failing one,
    the first `mention-ok`, which claims nothing and so answers either. A
    document in force is no finding, so only a mention is recorded against
    it, which is what keeps that mention alive when its document goes
    Active (ADR-105)."""
    from . import logic
    from .facts import Fact
    found: list[Fact] = []
    for i, (path, line, code) in enumerate(sites):
        found.append(Fact("site", (i, str(path), line, code)))
    for code in {c for _, _, c in sites} & set(docs):
        found.append(Fact("resolves", (code,)))
        if docs[code].citable:
            found.append(Fact("citable", (code,)))
    for a, ann in enumerate(result.annotations):
        d = ann.directive
        found.append(Fact("ann", (a, str(d.path), ann.kind)))
        found += [Fact("ann_code", (a, c)) for c in ann.codes]
        if d.scope == directives.FILE:
            found.append(Fact("ann_file", (a,)))
        else:
            found += [Fact("ann_line", (a, n)) for n in d.lines]
        if ann.problem:
            found.append(Fact("ann_problem", (a,)))
    derived = logic.derive("acknowledgements", found=found)
    excused = dict(derived.get("excused", ()))
    for i, (path, line, code) in enumerate(sites):
        ann = result.annotations[excused[i]] if i in excused else None
        pool = result.cited if code in docs else result.dangling
        pool.setdefault(code, []).append(Citation(path, line, code, ann))
    result.unused = frozenset(a for (a,) in derived.get("unused", ()))
    for a, code, _ in derived.get("lost", ()):
        lost = result.lost.setdefault(a, {})
        lost[code] = lost.get(code, 0) + 1


# ── Reporting ────────────────────────────────────────────────────────────


def _spread(sites: list[Citation], limit: int) -> list[Citation]:
    """Up to `limit` sites, one file at a time before repeating a file — a
    single file's five consecutive lines say much less than five files do."""
    if limit <= 0:
        return sites
    by_file: dict[Path, list[Citation]] = {}
    for c in sites:
        by_file.setdefault(c.path, []).append(c)
    picked: list[Citation] = []
    while len(picked) < limit and any(by_file.values()):
        for group in by_file.values():
            if group and len(picked) < limit:
                picked.append(group.pop(0))
    return picked


def flagged(result: Scan | None = None, docs: dict[str, Doc] | None = None):
    """(Doc, unexcused sites, excused count) for retired documents that are
    still cited without an acknowledgement — most-cited first."""
    docs = load_docs() if docs is None else docs
    result = scan(docs=docs) if result is None else result
    rows = []
    for code, sites in result.cited.items():
        doc = docs[code]
        if doc.citable:
            continue
        loud = [c for c in sites if c.excused_by is None]
        if loud:
            rows.append((doc, loud, len(sites) - len(loud)))
    return sorted(rows, key=lambda r: (-len(r[1]), r[0].code))


def _temp_shaped(code: str) -> bool:
    """Whether a code is spelled as a temporary one — `SOTA-tmpk3n9q` (#309).

    Read off the schemes rather than the tail alone, so a project whose prefix
    happens to precede a `tmp`-shaped word does not turn its prose into
    findings."""
    return any(s.temp_pattern.fullmatch(code) for s in current().schemes.values())


def dangling(result: Scan | None = None,
             docs: dict[str, Doc] | None = None,
             temps: bool = False) -> list[tuple[str, list[Citation], int]]:
    """(code, unexcused sites, excused count) for codes that name no document
    here — most-cited first.

    Three things look identical from here and read very differently: a typo, a
    number carried in from another project, and a fixture code in a test. Only
    a human can tell them apart, which is why this is a report and not an error
    (ADR-035) — and why `unresolved-ok` exists to retire the ones that are
    deliberate.

    A **fourth** does not look the same at all, and `temps` is the partition
    that separates it (#309). A temporary code cited here that no document
    here mints is another contribution's, and unlike the other three it has a
    deadline: while both branches are open the citation looks fine, and the
    moment the other one merges and numbers its code, this one points at a
    spelling that never existed on the trunk. `temps=True` selects those rows
    and the default excludes them, so each code is reported once, under the
    reading that carries its remedy."""
    result = scan(docs=docs) if result is None else result
    rows = []
    for code, sites in result.dangling.items():
        if _temp_shaped(code) is not temps:
            continue
        loud = [c for c in sites if c.excused_by is None]
        if loud:
            rows.append((code, loud, len(sites) - len(loud)))
    return sorted(rows, key=lambda r: (-len(r[1]), r[0]))


def _sites(loud: list[Citation]) -> str:
    """Every site as continuation lines of one row. The row stays one row, so
    `baseline` and `fail_on`, which count rows, count what they always did."""
    return "".join(f"\n    {c}"
                   for c in sorted(loud, key=lambda c: (str(c.path), c.line)))


def dangling_lines(result: Scan | None = None,
                   docs: dict[str, Doc] | None = None,
                   sites: bool = False) -> list[str]:
    out = []
    for code, loud, excused in dangling(result, docs):
        files = len({c.path for c in loud})
        tail = f", {excused} acknowledged" if excused else ""
        out.append(f"{code} resolves to no document, cited {len(loud)}× in "
                   f"{files} file(s){tail}" + (_sites(loud) if sites else ""))
    return out


def foreign_temp_lines(result: Scan | None = None,
                       docs: dict[str, Doc] | None = None,
                       sites: bool = False) -> list[str]:
    """The `foreign-temp-codes` rows: a temporary code cited here that nothing
    here mints (#309).

    The branch-side counterpart to `legacy_spellings()`, which reports the same
    defect after the fact — *"a row here means an in-flight branch merged after
    a concretization pass"* — when the fix is a hand edit in a later
    contribution. This fires while the author still has the context, and the
    remedy is to wait for the other branch or stop citing it."""
    out = []
    for code, loud, excused in dangling(result, docs, temps=True):
        files = len({c.path for c in loud})
        tail = f", {excused} acknowledged" if excused else ""
        out.append(f"{code} is not minted here, cited {len(loud)}× in "
                   f"{files} file(s){tail}" + (_sites(loud) if sites else ""))
    return out


def acknowledged_count(result: Scan | None = None,
                       docs: dict[str, Doc] | None = None) -> int:
    """How many references to retired documents an annotation excused. Printed
    every run: a suppression nobody counts is a suppression nobody notices."""
    docs = load_docs() if docs is None else docs
    result = scan(docs=docs) if result is None else result
    return sum(1 for code, sites in result.cited.items()
               if not docs[code].citable
               for c in sites if c.excused_by is not None)


def dangling_acknowledged_count(result: Scan | None = None,
                                docs: dict[str, Doc] | None = None,
                                temps: bool = False) -> int:
    """The same count for `unresolved-ok`. Both are printed on a clean run, so
    "nothing to report" can never mean "everything was silenced".

    `temps` partitions it the way `dangling` does (#309), so the two reports
    each account for their own rows and neither claims the other's."""
    result = scan(docs=docs) if result is None else result
    return sum(1 for code, sites in result.dangling.items()
               if _temp_shaped(code) is temps
               for c in sites if c.excused_by is not None)


def settled_codes(ann: Annotation, docs: dict[str, Doc]) -> list[str]:
    """The codes an `inactive-ok` names whose documents are in force now.

    Each is a claim of retirement that no longer holds, and the
    acknowledgement logic cannot let it answer for anything: a site of an
    Active document wants no excuse (`acknowledgements.lp`), which is also
    why `luria ack` refuses to write one. That makes the code dead weight in
    the directive whether or not the directive's other codes still answer for
    something, and removing it has one correct answer — so the lint names it
    and `luria repair` removes it, both reading this.

    A malformed annotation names none: its problem is the finding, and what
    it should have said is a judgement."""
    if ann.kind != DIRECTIVE or ann.problem:
        return []
    return sorted(c for c in ann.codes if c in docs and docs[c].citable)


def _now(codes: list[str], docs: dict[str, Doc]) -> str:
    """Why each code excuses nothing: "ADR-001 is Active now", or, for a
    status its scheme lists under `also_citable`, that status named as
    itself and why it counts. It is not passed off as Active, and not "now":
    a reading that was always Unavailable did not just become so."""
    by: dict[tuple[str, bool], list[str]] = {}
    for c in codes:
        by.setdefault((docs[c].status, docs[c].active), []).append(c)
    return "; ".join(
        f"{', '.join(cs)} is {status} now" if active else
        f"{', '.join(cs)} is {status}, which its scheme lists under "
        f"`also_citable`"
        for (status, active), cs in by.items())


def stale_annotations(result: Scan | None = None,
                      docs: dict[str, Doc] | None = None) -> list[str]:
    """Annotations that no longer excuse anything — the document went Active,
    the reference moved, or the annotation is malformed. A suppression that
    rots silently is the thing acknowledgements are supposed to prevent."""
    docs = load_docs() if docs is None else docs
    result = scan(docs=docs) if result is None else result
    out = []
    for ann in result.annotations:
        if ann.problem:
            line = f"{ann}: annotation {ann.problem}"
            # What the problem cost. A malformed annotation excuses nothing at
            # all, so the codes beside the bad one lose their acknowledgement
            # with it — say so here rather than leaving it to be found by
            # diffing two reports.
            lost = result.lost.get(result._index(ann), {})
            if lost:
                named = ", ".join(
                    f"{code} ({n} site{'' if n == 1 else 's'})"
                    for code, n in sorted(lost.items()))
                line += (f" — so it excuses nothing, leaving {named} "
                         "unacknowledged")
            out.append(line)
        elif not result.used(ann):
            named = ", ".join(sorted(ann.codes))
            if ann.kind in (DANGLING_DIRECTIVE, MENTION_DIRECTIVE):
                why = f"nothing in scope cites {named}"
            else:
                settled = settled_codes(ann, docs)
                why = (_now(settled, docs) if settled
                       else f"nothing in scope cites {named}")
            out.append(f"{ann}: annotation no longer applies — {why}")
        elif settled := settled_codes(ann, docs):
            # Still answering for its other codes, so not stale as a whole —
            # but these ones vouch for a retirement that is over.
            out.append(f"{ann}: annotation no longer applies to "
                       f"{', '.join(settled)} — {_now(settled, docs)}; "
                       "`luria repair` removes it from the directive")
    return sorted(out)


def summary_lines(result: Scan | None = None,
                  docs: dict[str, Doc] | None = None,
                  sites: bool = False) -> list[str]:
    """One row per flagged document. `luria lint` asks for its `sites` too:
    a finding that names a count and not a place sends the reader to rerun
    something else before they can fix anything."""
    out = []
    for doc, loud, excused in flagged(result, docs):
        files = len({c.path for c in loud})
        tail = f", {excused} acknowledged" if excused else ""
        out.append(f"{doc.code} is {doc.status}, cited {len(loud)}× in "
                   f"{files} file(s){tail} — {doc.title}"
                   + (_sites(loud) if sites else ""))
    return out


def warnings(sites: int = DEFAULT_SITES, result: Scan | None = None,
             docs: dict[str, Doc] | None = None) -> list[str]:
    """The summary, plus where to look."""
    docs = load_docs() if docs is None else docs
    result = scan(docs=docs) if result is None else result
    lines: list[str] = []
    for line, (_, loud, _) in zip(summary_lines(result, docs),
                                  flagged(result, docs)):
        lines.append(line)
        shown = _spread(loud, sites)
        lines += [f"    {c}"
                  for c in sorted(shown, key=lambda c: (str(c.path), c.line))]
        if len(loud) > len(shown):
            lines.append(f"    … and {len(loud) - len(shown)} more"
                         " (`luria reports` lists them)")
    return lines


def run(all: bool = False) -> None:
    """The reference-status report on the console; --all lists every site."""
    docs = load_docs()
    result = scan(docs=docs)
    rows = flagged(result, docs)
    excused = acknowledged_count(result, docs)

    if rows:
        note = f", {excused} acknowledged reference(s)" if excused else ""
        print(f"reference status: {len(rows)} retired document(s) cited "
              f"unacknowledged from current docs/code{note}", file=sys.stderr)
        for line in warnings(0 if all else DEFAULT_SITES, result, docs):
            print(f"  {line}", file=sys.stderr)
    else:
        print(f"reference status: no unacknowledged references to retired "
              f"documents ({excused} acknowledged)")

    loose_excused = dangling_acknowledged_count(result, docs)

    loose = dangling(result, docs)
    if not loose:
        print(f"reference status: every code resolves "
              f"({loose_excused} acknowledged)")
    if loose:
        print(f"reference status: {len(loose)} code(s) resolve to no document",
              file=sys.stderr)
        for code, sites, excused in loose:
            tail = f", {excused} acknowledged" if excused else ""
            print(f"  {code} — cited {len(sites)}×{tail}", file=sys.stderr)
            shown = _spread(sites, 0 if all else DEFAULT_SITES)
            for c in sorted(shown, key=lambda c: (str(c.path), c.line)):
                print(f"      {c}", file=sys.stderr)
            if len(sites) > len(shown):
                print(f"      … and {len(sites) - len(shown)} more", file=sys.stderr)

    stale = stale_annotations(result, docs)
    if stale:
        print(f"reference status: {len(stale)} annotation(s) no longer apply",
              file=sys.stderr)
        for line in stale:
            print(f"  {line}", file=sys.stderr)
            # warnings never fail the build


if __name__ == "__main__":
    import fire
    fire.Fire(run)
