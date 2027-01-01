#!/usr/bin/env python3
"""Find (and fix) documentation references that should be markdown hyperlinks.

The docs cite three kinds of internal reference constantly — ADRs (`ADR-004`),
design principles (`design-principles #13`) and GitHub issues/PRs (`#551`). Most
were already links; a long tail was bare text, so "read the ADR I just cited"
meant grepping `docs/decisions/` by hand.

This module is the shared scanner behind two callers:

  * `scripts/lint_docs.py` — reports bare references as lint violations
    (`make lint-docs`, CI).
  * `scripts/ci/link_doc_refs.py --fix` — rewrites them into links.

Both use the same masking rules, so the linter can never demand a rewrite the
fixer wouldn't make.

Masking
-------
A reference only counts when it sits in ordinary prose. Skipped: fenced and
inline code, HTML comments, autolinks and bare URLs, the label *and* target of
an existing markdown link, reference-style link definitions, and YAML
frontmatter — except an ADR's `summary:`, which is prose. The generator renders
a summary into `docs/decisions/README.md` *and* into
`docs/decisions/tags/<tag>.md`, one directory deeper, and rebases relative
targets per output, so a link written there is correct in both (ADR-005). The
rewrite is verified against the YAML rather than assumed safe.

Link bases
----------
Links are written relative to where the text is *rendered*, which is not always
where the file lives: `changelog.d/*.md` is assembled into `/CHANGELOG.md`
(ADR-002), and a journal entry — however deep in `devlog.d/2026/08/03/` —
renders into `docs/devlog/` (ADR-020). `link_base()` maps a path to the
directory its links must resolve from.
"""

# unresolved-ok-file: ADR-919, ADR-157, ADR-tmpxxxxx — illustrative codes in
# this module's
# prose. Two codes have left this list: DP-017, when a principle took that
# number and the mention resolved; and the DP code beside it, which never had
# a citation here at all — the composed remote spelling on the wikilink line
# is blanked before the local pattern reads it, so there was nothing to
# acknowledge. Naming it in this sentence would put one back.
from __future__ import annotations

from bisect import bisect_right
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml  # noqa: F401  (re-exported for callers that parse frontmatter)

from . import aliases, directives, remotes
from .adr_index import parse_frontmatter
from .config import Config, current
from . import writes


# ── Reference patterns ───────────────────────────────────────────────────
#
# Order matters: `design-principles #13` must win over the bare `#13` that
# would otherwise be read as issue 13.

DP_RE = re.compile(
    r"\b(?:(?:design[- ])?principles?|DP)"  # the doc, however it's spelled
    r"(?:\.md)?"                         # sometimes cited by filename
    r"\s*(?P<bold>\*\*)?\s*"             # `design-principles **#17**` occurs;
    r"#(?P<num>\d{1,3})\b(?(bold)\*\*)",  # close the bold only if we opened it
    re.IGNORECASE,
)
# The tail of "design principles #17 and #18" / "#17, #18": each sibling is a
# principle, carried by the label that opened the run.
DP_CHAIN_RE = re.compile(
    r"[ \t]*(?:,|;|and|or|&|/|\+)[ \t]*"
    r"(?P<ref>(?P<bold>\*\*)?#(?P<num>\d{1,3})\b(?(bold)\*\*))"
)
# Kept as a module constant because it is the shape the code-comment scan
# expects; per-project schemes come from `config.Scheme.pattern`.
ADR_RE = re.compile(r"\bADR[- ](?P<num>\d{1,4})\b")
# 1–4 digits keeps six-digit hex colours out; `(?!\w)` keeps `#123abc` out.
ISSUE_RE = re.compile(r"(?<![\w&#/])#(?P<num>\d{1,4})(?!\w)")

# `LU-#193` — one of a REMOTE's issues. Composed like `LU-ADR-013`: the
# prefix says whose namespace, and without it the number resolved through the
# citing project's own `issue_url` and silently named a different project's
# issue (#194). Built from the declared remotes, so an undeclared prefix is
# still ordinary prose followed by a local issue number.
def remote_issue_re() -> re.Pattern | None:
    prefixes = sorted(current().remotes, key=len, reverse=True)
    if not prefixes:
        return None
    alt = "|".join(re.escape(p) for p in prefixes)
    return re.compile(rf"(?<![\w-])(?P<prefix>{alt})-#(?P<num>\d{{1,4}})(?!\w)")

# A low `#N` is ambiguous: the docs also number principles, an ADR's open
# questions, user stories and gotchas the same way ("the dual of #1", "open
# question #3", "story #2", "gotcha #2"). Above the highest principle number the
# ambiguity is gone; at or below it, only an explicit cue makes it an issue —
# optionally reached through a run of already-cued siblings ("issues #376, #387").
ISSUE_CUE_RE = re.compile(
    r"(?:\bissues?|\bPRs?|\bpull requests?|\bresolves?|\bfix(?:es|ed)?"
    r"|\bcloses?|\btracked in|\btoward)\s*"
    r"(?:#\d{1,4}[\s,;]*(?:and|or|&|/|\+)?\s*)*$",
    re.IGNORECASE,
)



@dataclass(frozen=True)
class Ref:
    # "scheme" | "issue" | "remote". A scheme reference carries the prefix it
    # was found under in `prefix` — the linter is not allowed to know that
    # `ADR` is special (ADR-006), so there is no per-scheme kind.
    kind: str
    num: int
    start: int
    end: int
    text: str          # the matched source text
    line: int          # 1-based
    # For a remote reference, the two halves of `LU-ADR-013`: which project,
    # and which code in that project's namespace (ADR-016). Empty otherwise.
    remote: str = ""
    code: str = ""
    # Which configured scheme matched, for `kind == "scheme"`.
    prefix: str = ""

    def describe(self) -> str:
        if self.kind == "scheme":
            # A temporary code carries its tail in `code` (ADR-049); a
            # numeric one is spelled canonically, zero-padded.
            if self.code:
                return f"{self.prefix}-{self.code}"
            return f"{self.prefix}-{self.num:03d}"
        if self.kind == "remote":
            return self.text or f"{self.remote}-{self.code}"
        return f"#{self.num}"


# ── Masking ──────────────────────────────────────────────────────────────

FENCE_RE = re.compile(r"^[ \t]{0,3}(?P<fence>```+|~~~+)", re.MULTILINE)
CODE_SPAN_RE = re.compile(r"(?P<ticks>`+)(?:.|\n)*?(?P=ticks)")
COMMENT_RE = re.compile(r"<!--(?:.|\n)*?-->")
AUTOLINK_RE = re.compile(r"<[a-zA-Z][a-zA-Z0-9+.-]*:[^<>\s]*>")
BARE_URL_RE = re.compile(r"(?<![(<])\b[a-z][a-z0-9+.-]*://[^\s<>)\]]+")
LINK_RE = re.compile(r"!?\[(?P<label>[^\]]*)\]\((?P<target>[^)]*)\)")
REF_LINK_RE = re.compile(r"!?\[(?P<label>[^\]]*)\]\[[^\]]*\]")
LINK_DEF_RE = re.compile(r"^[ \t]{0,3}\[[^\]]+\]:.*$", re.MULTILINE)
LINK_DEF_LABEL_RE = re.compile(r"^[ \t]{0,3}\[([^\]]+)\]:", re.MULTILINE)
SHORTCUT_RE = re.compile(r"!?\[([^\]\[]+)\](?![(\[:])")
HTML_ANCHOR_RE = re.compile(r"<a\b[^>]*>(?:.|\n)*?</a>", re.IGNORECASE)
HTML_TAG_RE = re.compile(r"<[/!]?[A-Za-z][^<>]*>")

# CommonMark's HTML-block tag list (type 6). A line opening one of these starts
# a raw-HTML block that runs to the next blank line, and markdown inside it is
# NOT parsed — so a `[#104](…)` written there renders as literal brackets. The
# README's screenshot gallery is exactly this shape, so references inside an
# HTML block get an `<a href>` instead (see `html_block_spans`).
HTML_BLOCK_TAGS = (
    "address|article|aside|base|basefont|blockquote|body|caption|center|col|"
    "colgroup|dd|details|dialog|dir|div|dl|dt|fieldset|figcaption|figure|"
    "footer|form|frame|frameset|h1|h2|h3|h4|h5|h6|head|header|hr|html|iframe|"
    "legend|li|link|main|menu|menuitem|nav|noframes|ol|optgroup|option|p|param|"
    "section|source|summary|table|tbody|td|tfoot|th|thead|title|tr|track|ul"
)
HTML_BLOCK_START_RE = re.compile(
    rf"^ {{0,3}}</?(?:{HTML_BLOCK_TAGS})(?:[ \t/>]|$)", re.IGNORECASE
)


def _frontmatter_span(text: str) -> tuple[int, int] | None:
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---\n", 3)
    return None if end == -1 else (0, end + 5)


# The frontmatter keys whose values are PROSE, and so may carry links.
#
# Membership is decided by the generator, not by taste: a key is prose exactly
# when the generator renders its value as markdown somewhere. `summary:` is
# rendered into the index and the tag pages; `origin:` into the principle's
# metadata line. Relative targets are rebased per output (ADR-005), so a link
# written in either works in every place it lands.
#
# Everything else in frontmatter is data — `status:`, `issue:`, `tags:` — read
# by value and never rendered, where a link would simply be a link inside a
# data field. That is why this is a constant rather than configuration: a
# project cannot make a field prose by declaring it so, because the rendering
# is what makes it true.
# `status_note:` joined when the note left `status:` — it was always
# rendered (the index column, the site's record line), which is ADR-051's
# test for prose; only sharing a scalar with a data value kept it out.
PROSE_KEYS = ("summary", "origin", "status_note")

# A `formerly:` list is the record's memory of an address a document used to
# answer to. Naming an old code there is what the alias IS — a declaration,
# not a citation — so every scan that reads codes out of a file has to skip
# it, and for two different reasons: a sweep that rewrote the list would
# destroy the very trail the next migration derives its aliases from, and a
# reference scan that counted it would report every migration as having left
# a dangling reference behind (the document it names is, by construction, the
# one carrying the list). One definition because it is one exclusion.
FORMERLY_RE = re.compile(r"^formerly:\n(?:- .*\n)*", re.MULTILINE)

PROSE_KEY_RE = re.compile(
    r"^(?:" + "|".join(PROSE_KEYS) + r"):", re.MULTILINE)
NEXT_KEY_RE = re.compile(r"^(?=[A-Za-z_][\w-]*:|---[ \t]*$)", re.MULTILINE)


def prose_spans(text: str) -> list[tuple[int, int]]:
    """Every prose value in the frontmatter, in document order."""
    fm = _frontmatter_span(text)
    if not fm:
        return []
    head = text[:fm[1]]
    spans = []
    for key in PROSE_KEY_RE.finditer(head):
        nxt = NEXT_KEY_RE.search(head, key.end())
        spans.append((key.end(), nxt.start() if nxt else len(head)))
    return spans


def in_prose(spans: list[tuple[int, int]], pos: int) -> bool:
    return any(a <= pos < b for a, b in spans)


# The masks every scanner builds ask for the same file's fences and code spans
# several times over — `masked` alone asks for the fences twice — so each is
# kept for the last few texts. Keyed on the text itself, so an edit is a miss;
# a copy goes to each caller, so none can change another's spans.
_SPAN_MEMO = 64


def _fence_spans(text: str) -> list[tuple[int, int]]:
    """Spans covered by fenced code blocks, including their fence lines."""
    return list(_fence_spans_of(text))


@lru_cache(maxsize=_SPAN_MEMO)
def _fence_spans_of(text: str) -> tuple[tuple[int, int], ...]:
    spans: list[tuple[int, int]] = []
    open_at: int | None = None
    marker = ""
    for m in FENCE_RE.finditer(text):
        fence = m.group("fence")
        if open_at is None:
            open_at, marker = m.start(), fence[0] * 3
        elif fence.startswith(marker):
            end = text.find("\n", m.end())
            spans.append((open_at, len(text) if end == -1 else end + 1))
            open_at = None
    if open_at is not None:            # unclosed fence runs to EOF
        spans.append((open_at, len(text)))
    return tuple(spans)


def _code_span_spans(text: str) -> list[tuple[int, int]]:
    return list(_code_span_spans_of(text))


@lru_cache(maxsize=_SPAN_MEMO)
def _code_span_spans_of(text: str) -> tuple[tuple[int, int], ...]:
    """Inline code spans, paired *within a paragraph*.

    Pairing backticks across the whole document is what a first pass did, and it
    is wrong: one unbalanced backtick — inside a fenced block, or a stray one in
    7,000 lines of devlog — inverts which side of every later backtick is code,
    and `` `#123` `` gets linked inside its own code span. Fenced blocks are cut
    out first (they are masked separately anyway) and each remaining paragraph
    pairs independently, so a desync can't outlive one paragraph. A code span
    can't contain a blank line, so nothing legitimate is lost."""
    fences = _fence_spans(text)
    regions: list[tuple[int, int]] = []
    cursor = 0
    for a, b in fences:
        if cursor < a:
            regions.append((cursor, a))
        cursor = max(cursor, b)
    if cursor < len(text):
        regions.append((cursor, len(text)))

    spans: list[tuple[int, int]] = []
    for a, b in regions:
        offset = a
        # Capturing split so the separators stay in the list and offsets hold.
        for i, part in enumerate(re.split(r"((?<=\n)[ \t]*\n)", text[a:b])):
            if i % 2 == 0:
                for m in CODE_SPAN_RE.finditer(part):
                    spans.append((offset + m.start(), offset + m.end()))
            offset += len(part)
    return tuple(spans)


def html_block_spans(text: str) -> list[tuple[int, int]]:
    """Character spans of raw-HTML blocks — a block-tag line through the next
    blank line. Code fences win, so a fenced `<div>` isn't one."""
    fences = _fence_spans(text)

    def fenced(pos: int) -> bool:
        return any(a <= pos < b for a, b in fences)

    spans: list[tuple[int, int]] = []
    pos = 0
    open_at: int | None = None
    for line in text.splitlines(keepends=True):
        blank = not line.strip()
        if open_at is None:
            if not fenced(pos) and HTML_BLOCK_START_RE.match(line):
                open_at = pos
        elif blank:
            spans.append((open_at, pos))
            open_at = None
        pos += len(line)
    if open_at is not None:
        spans.append((open_at, len(text)))
    return spans


def code_spans(text: str) -> list[tuple[int, int]]:
    """Fenced blocks and inline code spans — where markdown shows an example
    rather than states one. Callers that need to read HTML comments (which
    `masked` hides) mask with this instead."""
    return _fence_spans(text) + _code_span_spans(text)


def in_html_block(pos: int, spans: list[tuple[int, int]]) -> bool:
    return any(a <= pos < b for a, b in spans)


# What an `unexempt:` directive can switch back on, and the spans it governs.
UNEXEMPT_REGIONS = {
    "codeblock": _fence_spans,
    "inline-code": _code_span_spans,
}
ANY_MD = Path("prose.md")           # suffix is all the directive parser needs

# The whole-document opt-out (#37). Every other directive is code-scoped —
# it excuses ONE code, and `-file` only widens where the excuse applies. This
# one is deliberately blunt: the tool for a fixture-heavy or vendored page,
# where a directive per code is maintenance without information. The price of
# bluntness is visibility — the reference report counts the files that carry
# it rather than hiding them (ADR-035).
UNLINTED = "unlinted"


def unlinted(path: Path, text: str) -> bool:
    """True when `path` opts out of reference checking wholesale:

        <!-- unlinted-file: — why this page is exempt -->

    Covers the bare-reference lint, wikilink handling and the
    reference-status scan. Everything else — frontmatter, titles, journal
    checks — still applies; this exempts the *references*, not the document."""
    return any(d.scope == directives.FILE
               for d in directives.find(path, text, {UNLINTED}))


def link_base(path: Path) -> Path:
    """Back-compat shim: the rule lives on the config (`Config.link_base`)."""
    return current().link_base(path)


def unexempt_spans(text: str, path: Path) -> list[tuple[int, int]]:
    """Character spans an `unexempt:` directive puts back under the linter.

    Code is exempt because code is quoted, not asserted — but a snippet in the
    docs can be quasi-prose, citing decisions the reader should be able to
    follow. `<!-- unexempt: codeblock -->` above a fence says so for that block.
    The caveat is inherent, not a bug: markdown inside a fence renders
    literally, so the link the linter then demands shows as `[ADR-157](…)` in
    the sample. That is the trade the directive exists to let an author make."""
    out: list[tuple[int, int]] = []
    for d in directives.find(path, text, {"unexempt"}):
        for arg in d.args:
            spans = UNEXEMPT_REGIONS.get(arg.lower())
            if spans is None:
                continue
            for start, end in spans(text):
                first = text.count("\n", 0, start) + 1
                last = text.count("\n", 0, max(start, end - 1)) + 1
                if any(d.covers(n) for n in range(first, last + 1)):
                    out.append((start, end))
    return out


def directive_problems(path: Path, text: str) -> list[str]:
    """Directives that silently do nothing — worse than no directive."""
    out = []
    for d in directives.find(path, text, {"unexempt"}):
        problem = directives.problems(d, set(UNEXEMPT_REGIONS))
        if problem:
            out.append(f"{path.name}:{d.line}: {problem} "
                       f"(known: {', '.join(sorted(UNEXEMPT_REGIONS))})")
    # A narrower-than-file `unlinted` governs nothing: the opt-out is
    # whole-document by design, and a directive that looks armed but isn't
    # is the failure this report exists for (DP-1).
    for d in directives.find(path, text, {UNLINTED}):
        if d.scope != directives.FILE:
            out.append(f"{path.name}:{d.line}: `unlinted` is file-scoped by "
                       "design — write `unlinted-file:`")
    return out


def masked(text: str, path: Path = ANY_MD) -> list[bool]:
    """One flag per character: True where a reference must be ignored."""
    mask = [False] * len(text)

    # Slices rather than a loop per character: the mask is built for every
    # file the scanners read, and a per-character loop was most of the cost.
    def cover(start: int, end: int) -> None:
        start, end = max(0, start), min(len(text), end)
        if start < end:
            mask[start:end] = [True] * (end - start)

    fm = _frontmatter_span(text)
    if fm:
        cover(*fm)
        for start, end in prose_spans(text):    # …except the prose keys
            if start < end:
                mask[start:end] = [False] * (end - start)
    for span in _fence_spans(text):
        cover(*span)
    for span in _code_span_spans(text):
        cover(*span)
    for regex in (COMMENT_RE, AUTOLINK_RE, BARE_URL_RE,
                  REF_LINK_RE, LINK_DEF_RE, HTML_ANCHOR_RE, HTML_TAG_RE):
        for m in regex.finditer(text):
            cover(m.start(), m.end())
    # An inline link: both halves are off-limits. The label already *is* the
    # hyperlink's text, and the target is a URL/path.
    for m in LINK_RE.finditer(text):
        cover(m.start(), m.end())
    # A wikilink is a typed reference with its own check and fixer pass
    # (ADR-025) — the prose scanner reporting its inner code too would demand
    # the same link twice.
    for m in WIKILINK_RE.finditer(text):
        cover(m.start(), m.end())
    # Shortcut reference links — `[ADR-919]` with an `[ADR-919]: …` definition
    # further down. Already a hyperlink; only the *undefined* ones are bare.
    labels = {m.group(1).strip().lower() for m in LINK_DEF_LABEL_RE.finditer(text)}
    for m in SHORTCUT_RE.finditer(text):
        if m.group(1).strip().lower() in labels:
            cover(m.start(), m.end())
    # …and last, put back whatever an `unexempt:` directive asked for.
    for start, end in unexempt_spans(text, path):
        start, end = max(0, start), min(len(text), end)
        if start < end:
            mask[start:end] = [False] * (end - start)
    return mask


def find_refs(text: str, path: Path = ANY_MD) -> list[Ref]:
    """All unlinked references in `text`, in source order.

    A fact of the file, kept between runs (ADR-162) — unless an
    `unexempt:` in it carries a date, since then the mask depends on the day
    as well as the text."""
    if path is ANY_MD or any(
            d.expires for d in directives._parse(path, text, {"unexempt"})):
        return _find_refs(text, path)
    from . import fact_cache
    return list(fact_cache.memo("refs", path, text,
                                lambda t: _find_refs(t, path)))


def _find_refs(text: str, path: Path = ANY_MD) -> list[Ref]:
    mask = masked(text, path)
    line_of = _line_index(text)
    claimed = [False] * len(text)
    refs: list[Ref] = []

    def take(kind: str, num: int, start: int, end: int,
             prefix: str = "") -> bool:
        if any(mask[start:end]) or any(claimed[start:end]):
            return False
        claimed[start:end] = [True] * (end - start)
        refs.append(Ref(kind, num, start, end, text[start:end], line_of(start),
                        prefix=prefix))
        return True

    # Remotes first: `LU-ADR-013` must claim its whole span before the local
    # ADR pattern reads the tail out of the middle of it and links a foreign
    # reference to a local file (ADR-016).
    for rref in remotes.references(text):
        if any(mask[rref.start:rref.end]) or any(claimed[rref.start:rref.end]):
            continue
        claimed[rref.start:rref.end] = [True] * (rref.end - rref.start)
        # A scheme-shaped tail carries a number; a uid need not (ADR-024) —
        # `num` is display-only for remote refs, so 0 is a placeholder, not
        # a claim.
        tail_num = rref.tail.rsplit("-", 1)[-1]
        refs.append(Ref("remote", int(tail_num) if tail_num.isdigit() else 0,
                        rref.start, rref.end, rref.text, line_of(rref.start),
                        remote=rref.prefix, code=rref.tail))

    # Every configured scheme, by its own pattern (ADR-006). `DP_RE` runs first
    # and separately because it also matches the *prose* spelling — "design
    # principles #17" — which no scheme pattern covers; the code spelling
    # `DP-17` arrives with the schemes, like every other prefix.
    #
    # This loop used to be `ADR_RE` alone, which meant a project that
    # configured `RFC` or `SPEC` got indexes, tag pages and `luria new rfc`
    # but no reference checking at all: `RFC-7` in prose was neither linked
    # nor reported. The generality ADR-006 promised stopped one layer short of
    # the linter, which is the layer the promise was about.
    schemes = current().schemes
    dp_prefix = next((s.prefix for s in schemes.values()
                      if s.render == "document"), "")
    patterns: list[tuple[str, str, re.Pattern]] = [("scheme", dp_prefix, DP_RE)] \
        if dp_prefix else []
    patterns += [("scheme", s.prefix, s.pattern) for s in schemes.values()]
    # unresolved-ok: ADR-tmp47fje — ADR-049's example of the shape
    # Temporary codes (ADR-049): `ADR-tmp47fje`, the merge-allocated shape.
    # Matched for every scheme, not just merge-allocated ones — a temp code
    # can outlive its scheme's dial via an `formerly:` alias, and a reference's
    # validity shouldn't depend on a setting that may have changed since.
    patterns += [("scheme", s.prefix, s.temp_pattern) for s in schemes.values()]
    if (remote_issues := remote_issue_re()) is not None:
        patterns += [("remote-issue", "", remote_issues)]
    patterns += [("issue", "", ISSUE_RE)]

    for kind, prefix, regex in patterns:
        # A scheme's code and temp-code patterns both open with the literal
        # prefix, so a text without it cannot match either. Checked before
        # the regex because a record with many schemes runs two per scheme
        # over every file, and most files name few of them. `DP_RE` is
        # exempt: it matches the prose spelling, which has no prefix.
        if (kind == "scheme" and regex is not DP_RE
                and prefix not in text and re.escape(prefix) == prefix):
            continue
        for m in regex.finditer(text):
            start, end = m.start(), m.end()
            if any(mask[start:end]) or any(claimed[start:end]):
                continue
            claimed[start:end] = [True] * (end - start)
            tail = m.groupdict().get("tail") or ""
            if kind == "remote-issue":
                refs.append(Ref(kind, int(m.group("num")), start, end,
                                text[start:end], line_of(start),
                                remote=m.group("prefix")))
                continue
            refs.append(Ref(kind, 0 if tail else int(m.group("num")), start,
                            end, text[start:end], line_of(start),
                            prefix=prefix, code=tail))
            if regex is not DP_RE:
                continue
            # "design principles #17 and #18" — the label governs the whole run,
            # so the siblings are principles too, not issues 18 and 19.
            cursor = m.end()
            while (chain := DP_CHAIN_RE.match(text, cursor)) and take(
                    "scheme", int(chain.group("num")), chain.start("ref"),
                    chain.end("ref"), prefix):
                cursor = chain.end()
    refs.sort(key=lambda r: r.start)
    return refs


def _line_index(text: str):
    starts = [0]
    i = text.find("\n")
    while i != -1:
        starts.append(i + 1)
        i = text.find("\n", i + 1)

    def line_of(pos: int) -> int:
        # The last line starting at or before `pos`, counted from 1.
        return max(bisect_right(starts, pos), 1)

    return line_of


# ── Resolution ───────────────────────────────────────────────────────────


# ── Wikilinks ────────────────────────────────────────────────────────────

# `[[ADR-013]]`, `[[SG-DP-18]]`, `[[ARXIV-2403.05530|the Gemini report]]` —
# the author asserting "this is a reference, link it" (ADR-025). No prose
# heuristics apply inside the brackets, and one that resolves to nothing is a
# lint violation rather than a silently-bare code: the request was explicit,
# so the refusal must be too (DP-1).
WIKILINK_RE = re.compile(r"\[\[([^\][|]+?)(?:\|([^\][]+))?\]\]")


@dataclass(frozen=True)
class Wikilink:
    inner: str
    label: str
    start: int
    end: int
    line: int
    target: str | None      # resolved URL/path, or None
    # `[[extends::LIT-2]]` — the relation this citation stands in (#333),
    # written after the expanded link as the statement it abbreviates.
    relation: str = ""


# `relation::` ahead of the code: Semantic MediaWiki's spelling of a typed
# link, and the field name this document's frontmatter would hold it under.
RELATION_PREFIX_RE = re.compile(r"^\s*([A-Za-z_][\w-]*)\s*::\s*")


def wikilink_target(inner: str, source: Path) -> str | None:
    """What `[[inner]]` links to, cited from `source`. Tries, in order: a
    foreign code in any registered shape (ADR-016, ADR-024), a local scheme
    code, and an issue number. The brackets are the cue, so the low-`#N`
    ambiguity rule never applies here."""
    cfg = current()
    base = cfg.link_base(source)
    parsed = remotes.parse_code(inner)
    if parsed is not None:
        return remotes.link(*parsed) or None
    for scheme in cfg.schemes.values():
        t = re.fullmatch(rf"{scheme.prefix}-({scheme.TEMP_TAIL})", inner)
        if t:
            return _temp_target(scheme, t.group(1), source, base)
        m = re.fullmatch(rf"{scheme.prefix}[- ]0*(\d+)", inner, re.IGNORECASE)
        if not m:
            # A spelling the scheme renders from frontmatter (#219). Looked
            # up rather than pattern-matched: the map is what decides, so a
            # shape that resolves to nothing was never a reference. Same rule
            # `legacy_spellings` states — precision comes from resolution.
            entry = aliases.alias_map().get(inner)
            if entry is not None and entry.code.startswith(f"{scheme.prefix}-"):
                m = re.fullmatch(rf"{scheme.prefix}-0*(\d+)", entry.code)
            if not m:
                continue
        n = int(m.group(1))
        # `cite = "page"` (the default) has nothing to add here: the page IS
        # the document's own file, which is what the index path below already
        # resolves. Only citing the assembled view is a different answer.
        if scheme.render == "document" and scheme.output and scheme.cite == "view":
            anchor = f"{scheme.prefix.lower()}-{n}"
            if scheme.output == cfg.design_principles:
                anchor = dp_anchors().get(n) or anchor
            if source == scheme.output:
                return f"#{anchor}"
            return f"{_relative(scheme.output, base)}#{anchor}"
        target = scheme.documents().get(n)
        if target is None or target == source:
            return None
        return _relative(target, base)
    if m := re.fullmatch(r"#(\d+)", inner):
        return cfg.issue_url.format(n=int(m.group(1))) if cfg.issue_url else None
    return None


def wikilinks(text: str, source: Path = ANY_MD) -> list[Wikilink]:
    """Every `[[…]]` in prose, resolved where possible. Quoted regions are
    specimens, comments are instructions, and frontmatter is data — except
    the summary, which is prose here as everywhere (ADR-005)."""
    if unlinted(source, text):
        return []
    skip = code_spans(text)
    skip += [m.span() for m in COMMENT_RE.finditer(text)]
    if fm := _frontmatter_span(text):
        cursor = fm[0]
        for a, b in prose_spans(text):
            skip.append((cursor, a))
            cursor = b
        skip.append((cursor, fm[1]))
    out = []
    for m in WIKILINK_RE.finditer(text):
        if any(a <= m.start() < b for a, b in skip):
            continue
        inner = m.group(1).strip()
        relation = ""
        if typed := RELATION_PREFIX_RE.match(inner):
            relation, inner = typed.group(1), inner[typed.end():].strip()
        label = (m.group(2) or inner).strip()
        out.append(Wikilink(inner, label, m.start(), m.end(),
                            text.count("\n", 0, m.start()) + 1,
                            wikilink_target(inner, source), relation))
    return out


def expand_wikilinks(text: str, source: Path) -> tuple[str, int]:
    """Rewrite every resolvable wikilink as a markdown link (an `<a href>`
    inside a raw-HTML block, where markdown wouldn't render). Unresolvable
    ones are left in place for the lint to name."""
    from . import annotations                     # local: avoids a cycle
    html = html_block_spans(text)
    out, cursor, n = [], 0, 0
    for w in wikilinks(text, source):
        if w.target is None:
            continue
        # A relation this document cannot hold would expand into a comment
        # nothing reads — a statement silently dropped. Left for the lint.
        if w.relation and not annotations.holds(source, w.relation):
            continue
        out.append(text[cursor:w.start])
        if in_html_block(w.start, html):
            out.append(f'<a href="{w.target}">{w.label}</a>')
        else:
            out.append(f"[{w.label}]({w.target})")
        # `[[extends::LIT-2]]` is shorthand for a citation plus the relation
        # statement beside it — the same directive grammar as every
        # acknowledgement, so it gets their scopes and `— reason` for free.
        if w.relation:
            code = annotations.canonical(w.inner) or w.inner
            out.append(f"<!-- {annotations.PREFIX}{w.relation}: {code} -->")
        cursor = w.end
        n += 1
    out.append(text[cursor:])
    return "".join(out), n


def adr_paths() -> dict[int, Path]:
    """The ADR scheme's documents — {} when the project has no ADR scheme,
    which is a legal record shape now that a declared `schemes` family
    replaces the defaults (ADR-047). Kept as a named helper because the two
    entry points precompute it for the common case."""
    scheme = current().schemes.get("ADR")
    return scheme.documents() if scheme else {}


# Read either spelling, emit `id` (ADR-099): a project whose
# principles are still one hand-written file may anchor them by `name`, and
# that file resolves fine in the repository — it is only the published site
# that cannot reach it, which is the finding, not a reason to stop reading it.
EXPLICIT_ANCHOR_RE = re.compile(r'^<a (?:id|name)="[a-z]+-(\d+)"></a>\s*$')
HEADING_ANCHOR_RE = re.compile(r"^##\s+(\d+)\.\s+(.+?)\s*$")


def dp_anchors() -> dict[int, str]:
    """Principle number → the anchor a link to it should use.

    An explicit `<a name="dp-13"></a>` wins over the heading's own slug, because
    a principle is a living document: reword one and every heading-derived link
    to it stops resolving, silently. The generator emits explicit anchors
    (ADR-012), but a project whose principles are still one hand-written file
    has only headings, and those still work."""
    anchors: dict[int, str] = {}
    principles = current().design_principles
    if not principles.exists():
        return {}
    for line in principles.read_text(encoding="utf-8").splitlines():
        if m := EXPLICIT_ANCHOR_RE.match(line):
            anchors[int(m.group(1))] = line.split('"')[1]
        elif m := HEADING_ANCHOR_RE.match(line):
            num = int(m.group(1))
            if num in anchors:                     # explicit anchor already won
                continue
            slug = re.sub(r"[^a-z0-9 -]", "", f"{num}. {m.group(2)}".lower())
            anchors[num] = slug.replace(" ", "-")
    return anchors


# The optional `"title"` is where a relation annotation lives
# (`[LIT-2](LIT-002.md "extends")`, #333), so a link carrying one is still a
# link to every reader of this pattern.
LINK_TITLE = r'(?:\s+"([^"\n]*)")?'
MD_LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)\s]+)" + LINK_TITLE + r"\)")


def _anchor_number(scheme, anchor: str) -> int | None:
    """Which of `scheme`'s documents an anchor in its assembled view names.

    The inverse of the two spellings the anchor can have: the constructed
    `prefix-N`, and — for the principles document — whatever `dp_anchors`
    discovered there, which may be a heading slug from a project that writes
    its principles by hand."""
    m = re.fullmatch(rf"{scheme.prefix.lower()}-0*(\d+)", anchor, re.IGNORECASE)
    if m:
        return int(m.group(1))
    if scheme.output == current().design_principles:
        for number, discovered in dp_anchors().items():
            if discovered == anchor:
                return number
    return None


def retarget_view_citations(text: str, source: Path) -> tuple[str, int]:
    """Rewrite links that point INTO a document-rendered scheme's assembled
    view at the cited document's own page, for a scheme whose `cite` is
    "page". Returns the new text and how many links moved.

    Flipping `cite` changes what a citation resolves to, which is enough for
    every reference written from then on. It is not enough for the record you
    already have: those citations are plain markdown links, and the linkifier
    spells BARE references — it has no reason to look at a link that is
    already written. On this project that was 330 links across 81 pages, so a
    switch that only governed future links would have fixed nothing a reader
    could see.

    Deliberately narrow. The link TEXT is untouched, because it is the
    author's sentence rather than a field. A link with no fragment is left
    alone: pointing at the whole assembled document is a real thing to do. An
    anchor that names no document is left alone too — rewriting it would swap
    a dead fragment for a dead FILE, which is worse and hides it from the
    lint."""
    cfg = current()
    schemes = [s for s in cfg.schemes.values()
               if s.render == "document" and s.output and s.cite == "page"]
    if not schemes:
        return text, 0
    base = cfg.link_base(source)
    skip = code_spans(text) + [m.span() for m in COMMENT_RE.finditer(text)]

    out, cursor, moved = [], 0, 0
    for m in MD_LINK_RE.finditer(text):
        if any(a <= m.start() < b for a, b in skip):
            continue
        target = m.group(2)
        path_part, sep, fragment = target.partition("#")
        if not sep or not fragment:
            continue
        for scheme in schemes:
            if path_part:
                try:
                    cited = (base / path_part).resolve()
                except OSError:                      # pragma: no cover
                    continue
                if cited != scheme.output.resolve():
                    continue
            elif source != scheme.output:
                # A bare `#frag` is a link within whatever file this is. Only
                # the view's own text can mean a principle by it.
                continue
            number = _anchor_number(scheme, fragment)
            document = scheme.documents().get(number) if number else None
            if document is None or document == source:
                continue
            out.append(text[cursor:m.start()])
            title = f' "{m.group(3)}"' if m.group(3) is not None else ""
            out.append(f"[{m.group(1)}]({_relative(document, base)}{title})")
            cursor = m.end()
            moved += 1
            break
    out.append(text[cursor:])
    return "".join(out), moved


def _relative(target: Path, base: Path) -> str:
    import os
    return os.path.relpath(target, base).replace(os.sep, "/")


def is_ambiguous_issue(ref: Ref, text: str, anchors: dict[int, str]) -> bool:
    """A `#N` small enough to be a principle number (or an ADR's third open
    question, or story 2) and with no cue saying otherwise. Left alone — a
    confidently wrong link is worse than a number the reader has to look up."""
    if ref.kind != "issue" or ref.num > max(anchors, default=0):
        return False
    return not ISSUE_CUE_RE.search(text[max(0, ref.start - 120):ref.start])


def upgrade_legacy_spellings() -> list[Path]:
    """Rewrite every already-concretized old spelling to the code it became,
    and return the files that changed (#312).

    The counterpart to `legacy_spellings()`, which reports these and named
    `luria link --fix` as the remedy — a command that clears the bare form and
    is designed to leave the other two alone (#310). Concretization cannot
    take them either: it applies a *pending* rename, and by the time a branch
    cites another branch's numbered code there is none left to apply (#309).
    So the rows were reported by one command, disowned by a second and
    unreachable by a third, and the fix was a hand edit every time.

    Two of the three shapes are taken. The **bare** code, which `link --fix`
    also handles, and — unlike `link --fix` — a code inside an **existing
    link**, in its label or its target or both: a link pointing at
    `ADR-tmpxxxxx.md` is broken, and a label spelling a retired name says
    something untrue. Neither has a reading as a deliberate quotation.

    A **code span** does, and is left, along with a fenced block. The opposite
    was implemented first, on an argument that looked decisive —
    `concretize._rewrite_files` is a plain `str.replace` over the whole file,
    so in-tree a sweep modernizes backticks too, and sparing one here would
    make the fixer disagree with the concretizer about the same text. The
    first live run refuted it, on this repository's own `CHANGELOG.md`:

        ADR-111 landed on main as a live `ADR-tmpxxxxx` in the example

    The sentence is *about* the old spelling. Upgrading it produces "landed on
    main as a live `ADR-111`", which is false. The concretizer would indeed
    have flattened it, and that is a thing the concretizer gets wrong on the
    rare prose that quotes a code — not a licence to repeat it in a command
    that runs long after the quotation was written deliberately.

    A quoted spelling is cleared with a `legacy-ok:` directive instead (#314),
    and one acknowledged that way is left here too, in a code span or not.

    `formerly:` is skipped for the reason `legacy_spellings()` skips it — that
    block is the alias record rather than a citation, and rewriting it would
    replace a document's memory of its own former spelling with its current
    one, destroying exactly the provenance the field exists to hold. In-tree
    the question never arises, since `concretize` writes `formerly:` after its
    sweep; it arises here because this command runs long afterwards."""
    from . import bindings
    cfg = current()
    files = bindings.files("legacy-spellings")
    changed: list[Path] = []
    seen: set[Path] = set()
    for path in files:
        if path in seen:
            continue
        seen.add(path)
        text = path.read_text(encoding="utf-8")
        # Every temporary spelling is `PREFIX-tmp…` (`Scheme.temp_pattern`),
        # so a file without one holds none, and its spans are not computed.
        if "-tmp" not in text:
            continue
        keep = (_fence_spans(text) + _code_span_spans(text)
                + [m.span() for m in
                   re.finditer(r"^formerly:(?:\n- .*)*", text, re.MULTILINE)])
        oks = _legacy_oks(path, text)
        keep += [d.span for d in oks]
        edits: list[tuple[int, int, str]] = []
        for scheme in cfg.schemes.values():
            # The temp pattern opens with the prefix and its hyphen.
            if (f"{scheme.prefix}-" not in text
                    and re.escape(scheme.prefix) == scheme.prefix):
                continue
            live = None
            for m in scheme.temp_pattern.finditer(text):
                if any(a <= m.start() < b for a, b in keep):
                    continue
                if any(m.group(0) in d.args
                       and d.covers(text.count("\n", 0, m.start()) + 1)
                       for d in oks):
                    continue
                tail = m.group("tail")
                if live is None:
                    live = scheme.temp_documents()
                if tail in live:
                    continue
                number = alias_number(scheme, tail)
                if number is None:
                    continue
                edits.append((m.start(), m.end(), scheme.code(number)))
        if not edits:
            continue
        for start, end, replacement in sorted(edits, reverse=True):
            text = text[:start] + replacement + text[end:]
        writes.write_text(path, text)
        changed.append(path)
    return changed


LEGACY_OK = "legacy-ok"


def _legacy_oks(path: Path, text: str) -> list:
    """The file's `legacy-ok:` directives. Their own text spells the old code,
    so a caller skips their spans as well as what they cover (#314)."""
    from . import directives
    return (directives.find(path, text, {LEGACY_OK})
            if LEGACY_OK in text else [])


def legacy_spellings() -> list[str]:
    """The unacknowledged rows of `legacy_findings`."""
    return legacy_findings()[0]


def legacy_findings() -> tuple[list[str], list[str]]:
    """Every citation still written in a concretized code's old spelling —
    `path:line CODE → CODE-NOW` — across the docs and the configured code
    globs (ADR-040's rung-1 warning class, `legacy-spellings`).

    Raw text on purpose, where the reference scanner masks: a legacy
    spelling inside an existing link's *label* is exactly the case the
    rewrite missed, and one in a code span is a quotation that the
    concretizer's own sweep would have modernized had it been in-tree at the
    time. Alias-gating is the precision: a temp-shaped string that resolves
    to no document is not a legacy spelling, it is either a live temp code
    (the branch's normal state) or prose noise, and neither belongs here.
    The in-tree steady state is an empty list — the sweep is full — so a
    row here means an in-flight branch merged after a concretization pass
    (#309), and `luria repair` upgrades it — every shape but a quotation in a
    code span or a fenced block, which stays quoted and is acknowledged
    instead (`upgrade_legacy_spellings`, #312; the directive, #314).

    Second, the `legacy-ok:` directives that acknowledge nothing."""
    from . import bindings, directives
    cfg = current()
    files = bindings.files("legacy-spellings")
    known: dict[tuple[str, str], int | None] = {}
    rows: list[str] = []
    stale: list[str] = []
    seen: set[Path] = set()
    for path in files:
        if path in seen:
            continue
        seen.add(path)
        text = path.read_text(encoding="utf-8")
        # No temporary spelling at all, and no directive about one.
        if "-tmp" not in text and LEGACY_OK not in text:
            continue
        oks = _legacy_oks(path, text)
        used: set[tuple[tuple[int, int], str]] = set()
        # The `formerly:` block is where an old spelling is SUPPOSED to
        # persist — it is the alias record, not a citation.
        formerly = [m.span() for m in
                    re.finditer(r"^formerly:(?:\n- .*)*", text, re.MULTILINE)]
        for scheme in cfg.schemes.values():
            # The temp pattern opens with the prefix and its hyphen.
            if (f"{scheme.prefix}-" not in text
                    and re.escape(scheme.prefix) == scheme.prefix):
                continue
            live = None
            for m in scheme.temp_pattern.finditer(text):
                if any(a <= m.start() < b for a, b in formerly):
                    continue
                tail = m.group("tail")
                key = (scheme.prefix, tail)
                if key not in known:
                    if live is None:
                        live = scheme.temp_documents()
                    known[key] = (None if tail in live
                                  else alias_number(scheme, tail))
                number = known[key]
                if number is None:
                    continue
                if any(d.span[0] <= m.start() < d.span[1] for d in oks):
                    continue
                line = text.count("\n", 0, m.start()) + 1
                acks = [d for d in oks
                        if d.covers(line) and m.group(0) in d.args]
                if acks:
                    used.update((d.span, m.group(0)) for d in acks)
                    continue
                rows.append(f"{cfg.rel(path)}:{line} {m.group(0)} → "
                            f"{scheme.code(number)}")
        for d in oks:
            idle = [a for a in d.args if (d.span, a) not in used]
            problem = directives.problems(d) or (
                f"`{LEGACY_OK}: {', '.join(idle)}` matches no old spelling"
                if idle else None)
            if problem:
                stale.append(f"{cfg.rel(path)}:{d.line}: {problem}")
    return sorted(rows), stale


def alias_number(scheme, tail: str) -> int | None:
    """The number a document answers to under another spelling — a temporary
    code it used to be (ADR-049), a `formerly:` entry from a migration, or a
    spelling its scheme renders from frontmatter (#219).

    Read from `aliases.alias_map`, which caches per config. It used to scan
    every document on demand, and the docstring's reason was sound while the
    only aliases were temporary codes nobody writes on purpose: the path was
    rare. A spelling people *choose* to cite is not rare, so the scan became
    the wrong shape the moment derived aliases existed."""
    entry = aliases.alias_map().get(f"{scheme.prefix}-{tail}")
    return entry.number if entry is not None and entry.code.startswith(
        f"{scheme.prefix}-") else None


def _temp_target(scheme, tail: str, source: Path, base: Path) -> str | None:
    """Where a temporary code points, cited from `source` (ADR-049).

    A live temporary document wins: file link for an index scheme, a
    tail-keyed anchor in the assembled page for a document scheme. A tail
    with no live document may be a `formerly:` alias of a concretized
    document, which then resolves exactly as its number would — so a temp
    code cited somewhere the concretizer's rewrite cannot reach (a PR
    thread, a commit message, another repository, a branch cut before
    concretization) never goes dead, only stale in spelling. In-tree the
    sweep is full, history included (ADR-040), so an alias hit from a local
    file usually means an in-flight branch awaiting its next `--fix`."""
    cfg = current()
    live = scheme.temp_documents()
    documents = scheme.documents()
    page = scheme.output or cfg.design_principles
    target = live.get(tail)
    number = None
    if target is None:
        number = alias_number(scheme, tail)
        if number is None:
            return None
        target = documents.get(number)
    if target == source:
        return None
    if scheme.render != "document" or scheme.cite != "view":
        return _relative(target, base)
    if number is not None:
        anchor = f"{scheme.prefix.lower()}-{number}"
        if page == cfg.design_principles:
            anchor = dp_anchors().get(number) or anchor
    else:
        anchor = f"{scheme.prefix.lower()}-{tail}"
    if source == page:
        return f"#{anchor}"
    return f"{_relative(page, base)}#{anchor}"


def resolve(ref: Ref, source: Path, adrs: dict[int, Path],
            anchors: dict[int, str], text: str | None = None) -> str | None:
    """The link target for `ref` as cited from `source`, or None when the
    reference can't be resolved (an ADR number with no file), would be a
    self-link (an ADR citing itself, a principle citing itself), or is an
    ambiguous low `#N` (needs `text` to judge)."""
    cfg = current()
    base = cfg.link_base(source)
    if ref.kind == "remote":
        # A URL, never a relative path — it is a different repository, so no
        # `link_base` applies and the same target is right from every file.
        return remotes.resolve(ref.remote, ref.code) or None
    if ref.kind == "remote-issue":
        # Empty when the remote has no tracker — an arXiv id or a ticket key
        # has no issues, and `None` leaves it bare rather than pointing it at
        # this project's own (#194).
        return remotes.issue_link(ref.remote, ref.num) or None
    if ref.kind == "issue":
        if text is not None and is_ambiguous_issue(ref, text, anchors):
            return None
        # No `issue_url` configured means issue numbers aren't linkable here,
        # which is a legitimate project shape — say nothing rather than guess.
        return cfg.issue_url.format(n=ref.num) if cfg.issue_url else None
    scheme = cfg.schemes.get(ref.prefix)
    if scheme is None:
        return None
    if ref.code:
        # A temporary code (ADR-049): live on this branch, or a permanent
        # `formerly:` alias of a document already concretized.
        return _temp_target(scheme, ref.code, source, base)

    # The document's own file — every scheme but one that cites its assembled
    # view (`cite = "view"`, config.Scheme). `adrs` is passed in precomputed
    # for the common case; any other scheme reads its directory, which is why
    # `documents()` is the one place that glob lives.
    if scheme.render != "document" or scheme.cite != "view":
        target = (adrs if ref.prefix == "ADR" else scheme.documents()).get(
            ref.num)
        if target is None or target == source:
            return None
        return _relative(target, base)

    # `cite = "view"`: an anchor in the assembled page rather than the source.
    # `anchors` wins where it has an entry: it is discovered from the document
    # itself, so it carries the heading-derived anchors of a project whose
    # principles are still one hand-written file (ADR-012). Constructed
    # otherwise, which is the shape this generator emits.
    page = scheme.output or cfg.design_principles
    documents = scheme.documents()
    # Never link a document to itself. For an index-rendered scheme that is
    # `target == source` above; here the source is the *fragment*, which is a
    # different file from the page it assembles into — so without this, a
    # principle's own `# DP-001:` heading becomes a link to the document it is
    # part of, and the title check then fails on a heading that no longer
    # matches its frontmatter.
    if documents.get(ref.num) == source:
        return None
    anchor = (anchors.get(ref.num) if page == cfg.design_principles else None)
    if anchor is None:
        if ref.num not in documents:
            return None
        anchor = f"{scheme.prefix.lower()}-{ref.num}"
    if source == page:
        return f"#{anchor}"
    return f"{_relative(page, base)}#{anchor}"


def _absorb_brackets(text: str, ref: Ref) -> tuple[int, int]:
    """`[ADR-919]` — a shortcut reference link with no definition, so it renders
    as literal brackets. Swallow them rather than nesting a link inside, which
    would render as `[ADR-919]` with the text linked."""
    if (ref.start > 0 and text[ref.start - 1] == "["
            and ref.end < len(text) and text[ref.end] == "]"):
        return ref.start - 1, ref.end + 1
    return ref.start, ref.end


UNLINK_RE = re.compile(r"\[([^\]]+)\]\([^)\s]*\)")


def _frontmatter_survives(old: str, new: str) -> bool:
    """True when rewriting the summary only *added links* — the YAML still
    parses, every other key is untouched, and stripping the new links yields the
    original summary back.

    A prose value can be a quoted scalar, a folded block, or a plain multi-line
    scalar, and only the last of those has characters a link could disturb.
    Rather than enumerate which styles are safe, the rewrite is checked. The
    check lives here, not in the fixer, because the linter calls it too: a
    reference the fixer would decline to write must not be one the linter
    demands."""
    try:
        before, _ = parse_frontmatter(old)
        after, _ = parse_frontmatter(new)
    except yaml.YAMLError:
        return False
    if not before or not after:
        return False
    if {k: v for k, v in before.items() if k not in PROSE_KEYS} != \
       {k: v for k, v in after.items() if k not in PROSE_KEYS}:
        return False
    return all(UNLINK_RE.sub(r"\1", str(after.get(k, ""))) ==
               str(before.get(k, "")) for k in PROSE_KEYS)


def codes_in_title(title: str) -> list[str]:
    """The codes `title` cites, this project's and its remotes'. A code is
    how an address is displayed today, and may change, so a title does not
    carry one (ADR-190). In backticks it is a mention and passes; an issue
    number is not a code."""
    return [r.text for r in find_refs(title)
            if r.kind in ("scheme", "remote")]


_ANY_HEADING_RE = re.compile(r"^#+ .*$", re.MULTILINE)


def _title_heading(text: str) -> tuple[int, int] | None:
    """The H1 that repeats a document's `title:`: the first heading, when it
    is a level-one one under frontmatter."""
    fm = _frontmatter_span(text)
    if not fm:
        return None
    heading = _ANY_HEADING_RE.search(text, fm[1])
    return heading.span() if heading and heading[0].startswith("# ") else None


def rewritable_refs(text: str, source: Path, adrs: dict[int, Path],
                    anchors: dict[int, str]) -> list[Ref]:
    """The references `linkify` will actually turn into links — what the linter
    reports, so the two can never disagree."""
    if unlinted(source, text):
        return []
    refs = [r for r in find_refs(text, source)
            if resolve(r, source, adrs, anchors, text) is not None]
    # The H1 is a copy of `title:`, which is never linked: a link in the
    # copy alone is what made the two disagree (#393).
    if (h1 := _title_heading(text)) is not None:
        refs = [r for r in refs if not h1[0] <= r.start < h1[1]]
    spans = prose_spans(text)
    if not spans or not any(in_prose(spans, r.start) for r in refs):
        return refs
    if _frontmatter_survives(text, _apply(text, refs, source, adrs, anchors)):
        return refs
    return [r for r in refs if not in_prose(spans, r.start)]


def linkify(text: str, source: Path, adrs: dict[int, Path] | None = None,
            anchors: dict[int, str] | None = None) -> tuple[str, int]:
    """Rewrite every resolvable bare reference in `text` as a link.
    Returns the new text and the number of rewrites."""
    adrs = adr_paths() if adrs is None else adrs
    anchors = dp_anchors() if anchors is None else anchors
    text, expanded = expand_wikilinks(text, source)
    refs = rewritable_refs(text, source, adrs, anchors)
    return _apply(text, refs, source, adrs, anchors), len(refs) + expanded


def _label(ref: Ref) -> str:
    """What the written link says. The matched text, with one exception: a
    spelling the document *used* to have is a legacy spelling, and the fixer
    upgrades it to the canonical code (ADR-040) rather than engraving the old
    name into a fresh link.

    A **derived** alias is the opposite case and keeps its text (#219). It is
    not a stale spelling but a current one, rendered from the document's own
    frontmatter, and recovering an identifier a reader can interpret is the
    whole point of having it — canonicalizing it here would erase that on the
    first `luria link --fix`, silently, which is the failure this branch
    exists to avoid."""
    if ref.kind == "scheme" and ref.code:
        scheme = current().schemes.get(ref.prefix)
        if scheme is not None and ref.code not in scheme.temp_documents():
            entry = aliases.alias_map().get(f"{scheme.prefix}-{ref.code}")
            if entry is not None and entry.superseded:
                return scheme.code(entry.number)
    return ref.text


def _apply(text: str, refs: list[Ref], source: Path, adrs: dict[int, Path],
           anchors: dict[int, str]) -> str:
    html = html_block_spans(text)
    out, cursor = [], 0
    for ref in refs:
        target = resolve(ref, source, adrs, anchors, text)
        if target is None:
            continue
        start, end = _absorb_brackets(text, ref)
        out.append(text[cursor:start])
        label = _label(ref)
        if in_html_block(start, html):
            out.append(f'<a href="{target}">{label}</a>')
        else:
            out.append(f"[{label}]({target})")
        cursor = end
    out.append(text[cursor:])
    return "".join(out)


def source_files() -> list[Path]:
    """The record's own sources: what a role's `sources: true` names
    (ADR-182). Every fragment target, and the files in every scheme,
    fragment and journal directory, less generated ones — read from those
    declarations, so a new scheme is a source the moment it is declared
    rather than when someone remembers to add its glob (DP-003)."""
    from . import read_pass
    return list(read_pass.shared(("source_files", str(current().root)),
                                 _source_files, every_write=True))


def _source_files() -> list[Path]:
    cfg = current()
    paths = [cfg.root / f.target for f in cfg.fragments.values()]
    # Not `paths.docs`: everything there is a page luria or mantle writes
    # (ADR-021, ADR-177), so reading it only bought files to subtract, and a
    # subtraction list that missed one let `repair` edit mantle's page
    # behind it (ADR-180). Hand-written prose belongs in the record, or in
    # a role's `paths:` (ADR-182).
    # A scheme's directory need not sit under docs/ — the record layout puts
    # sources in `record/` (ADR-021) — so it is scanned on its own account
    # rather than by happening to be a descendant of somewhere else.
    for scheme in cfg.schemes.values():
        paths += sorted(scheme.dir.glob("*.md")) + sorted(scheme.dir.glob("*.stub"))
    for fragment_dir in cfg.fragments:
        paths += sorted((cfg.root / fragment_dir).glob("*.md"))
    # A journal's entries are nested (`yyyy/mm/dd/`), so rglob rather than glob.
    for journal in cfg.journals.values():
        paths += sorted(journal.dir.rglob("*.md"))
    seen, out = set(), []
    for path in paths:
        if path.exists() and path not in seen and not cfg.is_generated(path):
            seen.add(path)
            out.append(path)
    return out


# A wrapper that breaks at hyphens leaves `CLAIM-` ending one line and `1081`
# opening the next. The continuation may be indented (a folded YAML scalar, a
# list item's hang), and the code's tail is a number or a temporary tail. A
# folded scalar written back by a YAML dumper turns that line break into a
# space, so in frontmatter `CLAIM- 1081` on one line is the same defect; in
# the body it is how a record quotes the defect, and is left.
def _split_re(scheme) -> re.Pattern:
    return re.compile(rf"(?<![\w-]){re.escape(scheme.prefix)}-"
                      rf"(?P<gap>[ \t]*\n[ \t]*|[ \t]+)"
                      rf"(?P<tail>\d+|{scheme.TEMP_TAIL})(?![\w-])")


def _split_matches(text: str, path: Path | None = None
                   ) -> list[tuple[int, int, str]]:
    """`(start, end, code)` for each code split across a line at its hyphen
    whose rejoined spelling names a document or a former spelling of one.

    The candidates are a fact of the file, kept between runs when `path` is
    given (ADR-162); whether one names a document is asked every run."""
    if path is None:
        candidates = _split_candidates(text)
    else:
        from . import fact_cache
        candidates = fact_cache.memo("split-codes", path, text,
                                     _split_candidates)
    cfg = current()
    found: list[tuple[int, int, str]] = []
    for start, end, prefix, tail in candidates:
        scheme = cfg.schemes[prefix]
        if tail.isdigit():
            named = int(tail) in scheme.documents()
        else:
            named = tail in scheme.temp_documents()
        if named or alias_number(scheme, tail) is not None:
            found.append((start, end, f"{prefix}-{tail}"))
    return found


def _split_candidates(text: str) -> list[tuple[int, int, str, str]]:
    """Every code-shaped split, `(start, end, prefix, tail)`, before asking
    whether the joined code names anything."""
    cfg = current()
    keep = (_fence_spans(text) + _code_span_spans(text)
            + [m.span() for m in
               re.finditer(r"^formerly:(?:\n- .*)*", text, re.MULTILINE)])
    front = _frontmatter_span(text) or (0, 0)
    found: list[tuple[int, int, str, str]] = []
    for scheme in cfg.schemes.values():
        if f"{scheme.prefix}-" not in text:
            continue
        for m in _split_re(scheme).finditer(text):
            if any(a <= m.start() < b for a, b in keep):
                continue
            if "\n" not in m.group("gap") and not (
                    front[0] <= m.start() < front[1]):
                continue
            found.append((m.start(), m.end(), scheme.prefix, m.group("tail")))
    return found


def _reference_files() -> list[Path]:
    """What the split-code check reads, and its repair rewrites."""
    from . import bindings
    return bindings.files("split-codes")


def split_codes() -> list[str]:
    """Every code a line wrap split at its hyphen, as `path:line CODE-⏎TAIL →
    CODE` (the `split-codes` warning class).

    No scan reads `CLAIM-` at a line's end and `1081` at the next line's start
    as a code, so such a citation is never linked, never checked and never
    renumbered by concretization. Python's `textwrap` makes it by default
    (`break_on_hyphens`), and nucleation found 81 in one pass. A tail is
    rejoined only when the joined code names a document or one of its former
    spellings, so a hyphenated word that happens to end a line is left.

    `CODE- tail` on one line is reported in frontmatter only. There a YAML
    dumper writing back a wrapped folded scalar turns the line break into a
    space (nucleation had two). In the body no tool writes it, and where a
    record has it, it is a quotation of this defect (nucleation had two of
    those). Fenced blocks, code spans and `formerly:` lists are skipped, as
    `legacy_spellings()` skips them."""
    cfg = current()
    rows: list[str] = []
    for path in _reference_files():
        text = path.read_text(encoding="utf-8")
        for start, end, code in _split_matches(text, path):
            line = text.count("\n", 0, start) + 1
            prefix, tail = code.rsplit("-", 1)
            gap = "⏎" if "\n" in text[start:end] else " "
            rows.append(f"{cfg.rel(path)}:{line} {prefix}-{gap}{tail} → {code}")
    return sorted(rows)


def rejoin_split_codes() -> list[Path]:
    """Rejoin every code `split_codes()` reports, and return the files that
    changed. The repair runs it before the link fixer, so a rejoined code is
    linked in the same pass."""
    changed: list[Path] = []
    for path in _reference_files():
        text = path.read_text(encoding="utf-8")
        edits = _split_matches(text, path)
        if not edits:
            continue
        for start, end, code in sorted(edits, reverse=True):
            text = text[:start] + code + text[end:]
        writes.write_text(path, text)
        changed.append(path)
    return changed
