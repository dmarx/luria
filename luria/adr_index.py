#!/usr/bin/env python3
"""`luria index` — render luria's own views.

    luria index            # write the views
    luria index --check    # exit 1 if any of them is stale

A scheme's view used to be hand-maintained: every decision-bearing branch
appended a row to the same table and a link to the same category list. That
makes it the shared-file lock [DP-2](../docs/design-principles.md#dp-2) names,
and it *drifts*, because the row duplicates data the document already owns — in
the corpus this was extracted from, 45 of 155 rows disagreed with their own
decision's status (ADR-004).

So the view is generated. Since 3.0 luria writes only the views that are
its own, and mantle's publication (views.yaml) writes every page over the
record — a scheme's index and its per-value pages, a chain or a pattern's
page, a journal's books (ADR-171). What is left here:

  render = "document"   the read-as-a-whole shape — bodies concatenated
      docs/design-principles.md       stub prose + every principle in order

and the record description and the configuration reference. Adding a document means adding ONE file.

`--check` is what makes idempotency enforceable: a stale view is a failure
rather than a silent divergence — which only works because a generated
view's sources persist, unlike a collected one's (ADR-012).
"""

from __future__ import annotations

import copy
import os.path
import posixpath
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml

from . import derive, referents
from .config import current
from . import read_pass, writes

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



def view_dirs(nested: bool = True) -> list[Path]:
    """Every directory the generator owns outright. Anything in one of these
    it didn't render is an orphan — a stale tag page, a book from an old
    granularity, or a hand-written file that will read as generated (ADR-021).
    A collocated scheme (no separate `output`) contributes only its tag dir,
    because its view directory also holds the sources."""
    cfg = current()
    dirs: list[Path] = []
    # Same reasoning as `outputs`: an orphan in a nested record's view
    # directory is an orphan in this project.
    if nested:
        from .config import rooted
        for record in cfg.nested_records():
            with rooted(record):
                dirs += view_dirs(nested=False)
    return dirs


def orphans(rendered: dict[Path, str]) -> list[Path]:
    """Files in a view directory that nothing wrote. A file mantle's
    publication writes is mantle's, and so is a directory of its value pages
    or one it binds whole: it sweeps its own (ADR-171)."""
    cfg = current()
    theirs = {p.parent for p in cfg.published_values.values()}
    return [p for d in view_dirs() if d.is_dir() and d not in theirs
            for p in sorted(d.glob("*.md"))
            if p not in rendered and not cfg.publishes(p)]


def ignored(paths: list[Path]) -> set[Path]:
    """The subset of `paths` that git is configured to ignore.

    A generated view the project has gitignored is one it has decided not to
    keep — a page behind a CI artifact
    upload is the shape that exists in the wild. The staleness check has
    nothing to compare against there: a fresh clone never has the file, so
    *missing* reads as *stale*, and the remedy the failure prints — regenerate
    and commit the result — is the one thing `.gitignore` forbids. A check
    that cannot be satisfied is not a check; it is a permanently red job that
    teaches people to stop reading it, which is DP-1 wearing a green hat.

    Only `--check` consults this. Writing is unaffected: `luria index` still
    renders an ignored view, because *not committed* is not *not wanted* —
    that report is precisely what the artifact upload publishes.

    One `git check-ignore` for the whole set. Exit 1 means "nothing matched",
    the ordinary answer; anything else (not a repo, no git on PATH) means we
    cannot tell, and not-ignored is the answer that keeps checking."""
    if not paths:
        return set()
    try:
        out = subprocess.run(
            ["git", "check-ignore", "--", *(str(p) for p in paths)],
            cwd=current().root, capture_output=True, text=True)
    except OSError:
        return set()
    if out.returncode not in (0, 1):
        return set()
    return {Path(line).resolve() for line in out.stdout.splitlines() if line}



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


def outputs(nested: bool = True) -> dict[Path, str]:
    """Every view luria writes, keyed by path: the unit `luria index` writes
    and the lint's staleness check compares.

    None of its own any more. Every page luria rendered is mantle's
    publication's (ADR-171, ADR-180): a scheme's index and value pages, a
    scheme read as one page, the record description and the configuration
    reference. The function stays as the one place a view would be added,
    so the staleness check would cover it the moment it existed."""
    cfg = current()
    out: dict[Path, str] = {}
    # A nested record's views are this project's views too (ADR-078): rendered
    # here so `run` writes them and `staleness` compares them, with no second
    # implementation of either. Rendered under the CHILD's config, which is the
    # only one that knows its schemes — the parent would render nothing at all
    # for a scheme it has never heard of, and "nothing" is indistinguishable
    # from "current" (DP-15).
    #
    # `nested=False` on the recursion: one level is a section, two is a maze,
    # and the flag is what says so out loud rather than letting the absent
    # recursion look like an oversight.
    if nested:
        from .config import rooted
        for record in cfg.nested_records():
            with rooted(record):
                out.update(outputs(nested=False))
    return out


@dataclass(frozen=True)
class Staleness:
    """Everything the staleness check has to say about the tree.

    Two kinds, kept apart because each wants a different sentence: a view
    that differs from what the generator would write, and a file sitting in a
    view directory the generator never wrote."""
    stale: list[Path]
    orphaned: list[Path]

    @property
    def all(self) -> list[Path]:
        return self.stale + self.orphaned

    @property
    def any(self) -> bool:
        return bool(self.all)


def staleness(rendered: dict[Path, str] | None = None) -> Staleness:
    """The one answer to "is the committed tree current?", for
    `luria index --check`; `luria lint` reads only its `orphaned` field.

    It used to be computed twice, in two files, from the same three rules —
    which is the arrangement where a fix lands in one of them and the other
    keeps failing. It did: the gitignore exemption below was written in
    `--check` first, and `lint` went on rejecting the same tree. Now the
    lint asks no staleness question at all (ADR-068), and this stays one
    function so the orphan rule cannot fork either.

    A view the project gitignores is excluded from all three kinds. There is
    no committed copy to compare against — see `ignored`."""
    rendered = outputs() if rendered is None else rendered
    loose = orphans(rendered)
    skip = ignored(list(rendered) + loose)
    return Staleness(
        stale=[p for p, text in rendered.items()
               if p not in skip and (not p.exists() or p.read_text(encoding="utf-8") != text)],
        orphaned=[p for p in loose if p not in skip],
    )


# The opening marker of a README region luria filled until 3.0.
REGION = re.compile(r"<!-- luria:([a-z]+) -->")


def run(check: bool = False, verify: bool = False) -> None:
    """Regenerate luria's own views, of which there are none left: every
    page is mantle's publication's (ADR-171, ADR-180) and sources are
    `luria repair`'s. It still sweeps a view directory and names a README
    region luria no longer fills. --check exits 1
    if any view is stale instead of writing. --verify renders every view in
    memory, writes nothing, and reports what only the rendering can show:
    a hand-written file in a view directory and a fragment link that
    reaches nothing (`view_checks`)."""
    if verify:
        from . import view_checks
        view_checks.run()
        return
    # Views only. The source repairs that used to run first — a journal
    # entry's missing `created:`, a retired configuration reference — are
    # `luria repair`'s (ADR-068): a repair is committed on the branch
    # that authored the source, a view on the default branch alone, and one
    # command cannot write to two commit points.
    if check:
        report = staleness()
        if report.any:
            from . import ci
            print(f"stale ({ci.regenerate_remedy()}):", file=sys.stderr)
            for p in sorted(report.all):
                print(f"  {current().rel(p)}", file=sys.stderr)
            raise SystemExit(1)
        print("luria index: current")
        return

    rendered = outputs()
    cfg = current()
    for stale_file in orphans(rendered):
        writes.unlink(stale_file)
    for p, text in rendered.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        writes.write_text(p, text)
    # Name every scheme, not just the decisions: a project that adds one wants
    # to see it counted, and a scheme silently rendering nothing is the failure
    # this line exists to make visible (DP-1).
    from . import journal
    filed = {n: len(journal.entries(j)) for n, j in sorted(cfg.journals.items())}
    counted = ", ".join(
        [f"{len(load_scheme(s))} {p}s" for p, s in sorted(cfg.schemes.items())]
        + [f"{c} {n} entr{'y' if c == 1 else 'ies'}" for n, c in filed.items()])
    # Nested records are named rather than folded into the tally: "78 files
    # from 77 ADRs" is arithmetic nobody can check, and a record that silently
    # rendered nothing would look exactly like one that rendered correctly
    # (DP-1, DP-15).
    nested = cfg.nested_records()
    if nested:
        counted += ", plus " + ", ".join(
            sorted(r.relative_to(cfg.root).as_posix() for r in nested))
    print(f"Wrote {len(rendered)} file(s) from {counted}.")
    # luria filled marked regions of the README until 3.0: the badge counts,
    # a BibTeX entry from CITATION.cff, and where `luria site` published the
    # record. It fills none now (the README is a page mantle writes, like any
    # other), so a region still marked is said so on every run rather than
    # left to go stale in silence (DP-1).
    readme = cfg.root / "README.md"
    if readme.exists():
        for name in sorted(set(REGION.findall(readme.read_text(encoding="utf-8")))):
            print(f"README.md: luria fills no `luria:{name}` region since 3.0. "
                  "Keep what it holds as prose, or write the README with mantle, "
                  "and delete the region's two markers.")

if __name__ == "__main__":
    import fire
    fire.Fire(run)
