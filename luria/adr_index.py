#!/usr/bin/env python3
"""Reading a scheme's documents: frontmatter, body, title, status.

This module was `luria index`, which rendered a scheme's views from these
documents. mantle's publication writes every page now (ADR-171,
ADR-180), and the command is retired (ADR-tmpsxskv); what remains is the
reading the lint, `luria new`, the export and the rest share, so a
document is parsed one way everywhere (DP-004).
"""

from __future__ import annotations

import copy
import os.path
import posixpath
import re
from pathlib import Path

import yaml

from . import derive, referents
from .config import current
from . import read_pass

# unresolved-ok: ADR-tmp47fje — ADR-049's example of the shape, not a document
# The tail accepts a temporary code (`ADR-tmp47fje`, ADR-049) as well as a
# number: both are codes a heading legitimately carries.
TITLE_RE = re.compile(r"^#\s*[A-Z]+-[A-Za-z0-9]+\s*(?::|—|-)\s*")
CODE_PREFIX_RE = re.compile(r"^[A-Z]+-[A-Za-z0-9]+\s*(?::|—|-)\s*")


def heading_title(line: str, code: str | None = None) -> str:
    """The title an H1 carries, whether written `# CODE: Title` or `# Title`
    (#405). With `code`, only that document's own code is stripped, so a title
    that merely starts like a code (`# GPT-4: what it can do`) is kept whole;
    without it, any code-shaped prefix is."""
    text = re.sub(r"^#\s*", "", line.strip())
    if code is not None:
        return re.sub(rf"^{re.escape(code)}\s*(?::|—|-)\s*", "", text,
                      count=1).strip()
    return CODE_PREFIX_RE.sub("", text, count=1).strip()


TABLE_HEAD = "| # | Title | Summary | Status |\n|---|---|---|---|\n"

# A literal `|` in a summary is a cell delimiter to the table parser: the row
# grows extra columns, the summary truncates and its tail lands in the status
# column (#14). Escaping belongs to the renderer, not the author — a summary is
# prose, and GFM unescapes `\|` everywhere in a table, code spans included.
# `\\?\|` normalises rather than doubles: an author who already hand-escaped
# must not end up with `\\|`, which is a stray backslash and a broken row again.
_CELL_PIPE_RE = re.compile(r"\\?\|")


def escape_cell(text: str) -> str:
    """`text` as one table cell, however many `|` it contains."""
    return _CELL_PIPE_RE.sub(r"\\|", text)


# A markdown link with a *relative* target: not an anchor, not root-relative,
# not a URL scheme. Those are the only ones a change of output directory moves.
RELATIVE_LINK_RE = re.compile(r"(?<=\]\()(?![#/]|[A-Za-z][A-Za-z0-9+.-]*:)([^)\s]+)")


def rebase_links(text: str, prefix: str) -> str:
    """Rewrite relative link targets in `text` for an output `prefix` away.

    Summaries are authored relative to the scheme's *source* directory — the
    same base as the ADR body they were lifted from — and this index renders
    them into the view directory and again one level down in `tags/<tag>.md`.
    Owning the rendering is what lets a summary carry links at all: without
    this, no single relative target could be correct everywhere (ADR-005).

    The result is **normalized**, because a link that only a webserver's path
    resolver forgives is a link some readers lose: concatenation alone yields
    `../../record/decisions.d/../../docs/design-principles.md`, which GitHub
    collapses and a static-site generator does not (#13)."""
    if not prefix:
        return text
    return RELATIVE_LINK_RE.sub(
        lambda m: _normalize(prefix + m.group(1)), text)


def _normalize(target: str) -> str:
    """Collapse `a/../b` in a relative link target, fragment preserved.

    `posixpath` because these are URLs, not filesystem paths — the separator
    is `/` on every platform that renders the view."""
    path, sep, fragment = target.partition("#")
    return (posixpath.normpath(path) if path else path) + sep + fragment


def parse_frontmatter(text: str) -> tuple[dict, str]:
    """Split leading `---` YAML frontmatter from the body. Missing frontmatter
    yields an empty dict so a half-migrated tree still renders — lint reports
    the omission rather than the build crashing on it."""
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 3)
    if end == -1:
        return {}, text
    return _load_yaml(text[4 : end + 1]) or {}, text[end + 5 :]


# libyaml where the wheel has it, the pure-Python parser where it doesn't. The
# frontmatter of a record is small and there is a lot of it, so the loader is
# most of the parse cost — and `yaml.safe_load` silently takes the slow one.
_SafeLoader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


def _load_yaml(text: str):
    return yaml.load(text, Loader=_SafeLoader)


# path → ((mtime_ns, size), meta, body), on the same bargain `_NUMBER_CACHE`
# takes: every writer of a document bumps its mtime, so the cache invalidates
# itself and no caller has to remember to drop it. That property is what makes
# a cache safe here at all — `field_edit` and `repair` write documents mid-run
# and then read them back.
_DOCUMENT_CACHE: dict[Path, tuple[tuple[int, int], dict, str]] = {}


def read_document(path: Path) -> tuple[dict, str]:
    """This document's frontmatter and body, parsed at most once per revision.

    Every `Adr` construction parsed the file it names, and the schemes are
    loaded once per consumer rather than once per run: a 729-document record
    parsed 16,872 frontmatter blocks on one `luria lint`, about 23 per
    document, and the YAML was 70 of its 95 seconds (ADR-103, #249).

    The returned mapping is copied per caller. `Adr` folds derived fields into
    the dict it is handed, and a shared mapping would let one reading's
    derivation leak into the next — the failure the per-`Adr` resolver in
    `Adr.__init__` exists to avoid (#233), reintroduced one layer down."""
    meta, body = _parsed(path)
    return copy.deepcopy(meta), body


def read_shared(path: Path) -> tuple[dict, str]:
    """This document's frontmatter and body from the same cache, the mapping
    shared rather than copied: for a reader that only reads it, as a check
    does. A caller that may change the mapping uses `read_document`."""
    return _parsed(path)


def read_body(path: Path) -> str:
    """This document's body alone, from the same cache. No copy is made,
    because a string cannot be changed: a view wraps each document it
    reads, 186,000 times over nucleation's views, and copying frontmatter
    it never read for each was a sixth of rendering them."""
    return _parsed(path)[1]


def _parsed(path: Path) -> tuple[dict, str]:
    """The cached parse, shared: callers that may change the mapping copy
    it (`read_document`)."""
    try:
        st = path.stat()
    except OSError:
        return parse_frontmatter(path.read_text(encoding="utf-8"))
    key = (st.st_mtime_ns, st.st_size)
    hit = _DOCUMENT_CACHE.get(path)
    if hit is None or hit[0] != key:
        meta, body = parse_frontmatter(path.read_text(encoding="utf-8"))
        hit = (key, meta, body)
        _DOCUMENT_CACHE[path] = hit
    return hit[1], hit[2]


def forget_documents() -> None:
    """Drop the parse cache — for tests that rewrite a fixture faster than the
    filesystem's mtime resolution can distinguish."""
    _DOCUMENT_CACHE.clear()


class Adr:
    def __init__(self, path: Path, scheme=None):
        scheme = scheme or current().schemes["ADR"]
        self.path = path
        self.scheme = scheme
        self.prefix = scheme.prefix
        # Identity is the document's own `number:` where it has one, the
        # filename's number where it doesn't (#219).
        self.number = scheme.number_of(path)
        # A merge-allocated document awaiting concretization (ADR-049): no
        # number yet, addressed by its temporary tail.
        self.tail = scheme.temp_of(path)
        self.meta, body = read_document(path)
        # Derived fields resolve here, once, so every reader downstream — a
        # chain's invariant, a facet, a report column — meets an ordinary
        # field and needs to know nothing about where it came from (#216).
        # Safe to fold into `meta` because nothing writes a document back
        # through this object: frontmatter edits are text surgery
        # (`field_edit`), so a derived value can never be persisted.
        # A `from` derivation reads another document, so the resolver goes in
        # here too. Built per `Adr` rather than shared: a single reading is
        # one document and a handful of referents, and a longer-lived cache
        # would outlive the edit that invalidates it (#233).
        self.meta = derive.applied(self.meta, scheme.derived,
                                   referents.Lookup())
        # `title:` is the source of truth; the body's H1 is the fallback, so a
        # document written before the field existed — or in a project that
        # hasn't adopted it — still renders a title rather than a blank cell
        # (ADR-013).
        first = next((ln for ln in body.splitlines() if ln.startswith("#")), "")
        self.heading = heading_title(first)
        self.title = str(self.meta.get("title") or "").strip() or self.heading

    @property
    def code(self) -> str:
        if self.number is None and self.tail:
            return f"{self.prefix}-{self.tail}"
        return f"{self.prefix}-{self.number:03d}"

    @property
    def status(self) -> str:
        """The display form — `Superseded — by [X](…); note` — composed from
        the fields, a successor linked relative to the scheme directory the
        way a hand-written note's link was. `status_value`, `status_note`
        and `superseded_by` are the fields."""
        from . import statuses
        return statuses.display(
            statuses.of(self.meta, self.scheme),
            link=lambda c: f"[{c}]({t})" if (t := _link(c, self.scheme.dir)) else c)

    @property
    def superseded_by(self) -> tuple[str, ...]:
        from . import statuses
        return statuses.of(self.meta, self.scheme).superseded_by

    @property
    def status_value(self) -> str:
        from . import statuses
        return statuses.of(self.meta, self.scheme).value

    @property
    def status_note(self) -> str:
        from . import statuses
        return statuses.of(self.meta, self.scheme).note

    @property
    def tags(self) -> list[str]:
        """This document's values on its scheme's axis, or none when the
        scheme declares no axis (ADR-098)."""
        axis = getattr(self.scheme, "axis", "") or ""
        if not axis:
            return []
        # Not lower-cased. That was a `tags` convention the code applied to
        # every value, and it disagreed with the vocabulary check beside it,
        # which has always compared the value as written. An axis of `worlds`
        # whose values are `A` and `B` is the case it breaks (ADR-098).
        return [str(t).strip() for t in (self.meta.get(axis) or [])]

    def cell(self, prefix: str = "") -> str:
        """The Summary column: the `summary:` frontmatter, or empty.

        The row used to be one blob — summary when present, else title —
        under a column labelled "Title", a shape kept originally to make the
        migration byte-identical and outlived by its reason: any document
        with a summary showed its summary mislabelled as a title. The title
        now has its own column, so this one is honest about being optional —
        an empty cell is a document whose index row could say more, not a
        rendering fallback papering over the gap.

        A summary may carry relative links, written — like the ADR's body —
        relative to the scheme's source directory. `prefix` rebases them for
        output that renders somewhere else (ADR-005); it is the same prefix
        the row's own ADR link already took."""
        return rebase_links(str(self.meta.get("summary") or "").strip(), prefix)

    @property
    def version(self) -> int:
        """Which revision of this document's claim you are reading.

        Standard frontmatter for every scheme (ADR-016), not just principles.
        A decision is superseded rather than rewritten, so its version moves
        rarely — but "rarely" is not "never": a decision whose *scope* widens
        without its choice changing is a revision, and that is exactly the case
        a reader needs told apart from a fresh decision."""
        return int(self.meta.get("version", 1) or 1)

    @property
    def influences(self) -> list[str]:
        """The codes in the reference the scheme's `influence` role names —
        what shaped this document — or none when the scheme declares no
        such role. The field is an ordinary declared reference; this only
        reads it."""
        field = self.scheme.influence
        raw = self.meta.get(field) if field else None
        values = raw if isinstance(raw, list) else ([] if raw in (None, "") else [raw])
        return [str(x).strip() for x in values]

    def row(self, prefix: str = "") -> str:
        # unresolved-ok-block: ADR-919 — a stand-in number in the example below
        # Every rendered field is rebased, not just the ADR's own link: a
        # "Superseded — by [ADR-919](…)" note is prose too, and its link was
        # silently broken on the tag pages (four of them) until this existed.
        #
        # The version is shown only when it isn't 1. A column of 1s teaches
        # nothing; the field exists so a document that HAS been revised says so
        # where it is read (ADR-016).
        version = f" v{self.version}" if self.version > 1 else ""
        return (f"| [{self.code}]({prefix}{self.path.name}){version} "
                f"| {escape_cell(self.title)} "
                f"| {escape_cell(self.cell(prefix))} "
                f"| {escape_cell(rebase_links(self.status, prefix))} |")


def load_adrs() -> list[Adr]:
    """The ADR scheme's documents. Kept as its own name because the pending
    report is about decisions specifically, not about every scheme."""
    return load_scheme(current().schemes["ADR"])


def load_scheme(scheme) -> list[Adr]:
    """Every document in the scheme: numbered ascending, then any temporary
    documents (ADR-049) by their `date:` and name — they have no place in the
    sequence yet, so they read after it.

    Loaded once per pass (`read_pass`), and the list is the caller's own;
    the documents in it are shared, which is safe because nothing changes an
    `Adr` once it is built (frontmatter edits are text surgery)."""
    if not read_pass.active():
        return _read_scheme(scheme)

    def build() -> list[Adr]:
        loaded = _read_scheme(scheme)
        for doc in loaded:
            read_pass.offer(_document_key(doc.path, scheme), doc)
        return loaded
    return list(read_pass.shared(_scheme_key(scheme), build))


def document(path: Path, scheme) -> Adr:
    """The document at `path`, built once per pass — the one its scheme's
    load built, when the scheme was loaded first."""
    return read_pass.shared(_document_key(path, scheme),
                            lambda: Adr(path, scheme))


def _document_key(path: Path, scheme) -> tuple:
    return ("doc", scheme.prefix, path)


def _scheme_key(scheme) -> tuple:
    # By directory as well as prefix: a nested record (ADR-078) renders in
    # the same pass under its own config, where the same prefix is another
    # scheme.
    return ("scheme", str(scheme.dir), scheme.prefix)


def _read_scheme(scheme) -> list[Adr]:
    docs = [Adr(p, scheme) for p in scheme.documents().values()]
    temps = [Adr(p, scheme) for p in scheme.temp_documents().values()]
    temps.sort(key=lambda a: (str(a.meta.get("date", "")), a.path.name))
    return docs + temps




def _link(code: str, base: Path) -> str:
    """`ADR-004` → a link to that decision, relative to `base`.

    Relative to *where the text renders*, not where the fragment lives — the
    same rule the reference fixer follows for anything assembled elsewhere
    (ADR-005). An unresolvable code yields "", and the caller renders the bare
    code rather than a link to nothing (DP-1: say what you can, don't invent)."""
    try:
        prefix, number = code.split("-")
        path = current().schemes[prefix.upper()].documents().get(int(number))
    except (ValueError, KeyError):
        return ""
    return os.path.relpath(path, base) if path else ""
