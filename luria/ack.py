#!/usr/bin/env python3
"""`luria ack` — write an acknowledgement directive from the scan (#308).

    luria ack                                  # what can be acknowledged
    luria ack ADR-012 --reason "the decision this page replaced"
    luria ack ADR-012 --reason "..." --scope file
    luria ack ADR-012 --reason "..." --until 2026-12-01

An acknowledgement is the record's answer to a check that is right to see
something a person is right to leave: `unresolved-ok:` for a code that names
nothing on purpose. (A citation of a retired document is a reported
pattern's row now, which `pattern-ok:` acknowledges — ADR-167.) They are the escape hatch under `lint.fail_on`, so they are also the
one place where a mistake is silent — a directive naming a code that does not
exist suppresses nothing and reports nothing.

**The code comes from the scan, never from a person.** That is the whole
point, and it is not the typing it saves. Four acknowledgement failures in one
day of filing work downstream were all transcription errors between a report
that had the right answer and a file edited by hand: a directive vouching for
a document that was no longer retired, one naming a code that did not exist (a
`LIT` tail crossed with a `THEORY` prefix), one stale on arrival over an
`Active` document, and one citing a number before it was allocated. Written
from `Scan`, the first three are impossible and the fourth has nowhere to
occur.

**The reason is the one thing a person supplies**, and the command refuses
without it. A generated reason vouches for nothing, which is the failure the
directives exist to prevent — so there is no `--fix` that writes these in
bulk, and `luria repair` does not do it. `repair`'s contract is that a second
run changes nothing, which a judgement can never satisfy.

A code nothing cites any more is not a mechanical case; the citation may
have moved, and where the directive belongs is a judgement. `luria repair
--prune_stale` (`luria.prune`) is a person making that judgement for the
whole tree at once.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from . import directives, ref_status
from .config import current
from . import writes

# `<!--` for prose, `#` for everything else. Crude and deliberate: a directive
# has to OPEN its comment, so the only question is which marker opens one here,
# and the two shapes cover every file a record scans. A `.js` or `.rs` file
# takes `#` wrongly — but a role naming one is a project whose config
# says so, and this fails visibly rather than writing a directive that parses
# as nothing. Frontmatter is YAML whatever the file, so it takes `#`.
def _comment(path: Path, body: str, yaml: bool = False) -> str:
    if not yaml and path.suffix.lower() in (".md", ".markdown", ".html"):
        return f"<!-- {body} -->"
    return f"# {body}"


def _indent_of(line: str) -> str:
    return line[:len(line) - len(line.lstrip())]


def _file_scope_line(rows: list[str]) -> int:
    """Where a `-file` directive goes: the top, but below frontmatter.

    A `<!-- -->` above the opening `---` is not a comment in a document with
    frontmatter, it is the document's first line and the frontmatter is gone.
    The scope is the whole file either way, so the directive loses nothing by
    sitting one block lower."""
    if (fence := _fence_end(rows)):
        return fence + 1
    # A shebang is one only on the first line, and a coding line only on the
    # first two.
    at = 1
    if rows and rows[0].startswith("#!"):
        at = 2
    if at <= len(rows) and re.match(r"#.*coding[:=]", rows[at - 1]):
        at += 1
    return at


def _fence_end(rows: list[str]) -> int:
    """The line closing the frontmatter, or 0 where there is none: no opening
    fence, or one never closed, which is prose."""
    if not rows or rows[0].rstrip("\n") != "---":
        return 0
    return next((i for i, row in enumerate(rows[1:], start=2)
                 if row.rstrip("\n") == "---"), 0)


def _line_scope_line(rows: list[str], cited: int) -> int:
    """Where a line-scoped directive for the citation on line `cited` goes:
    the line above it, or in frontmatter the line above the key whose value
    holds it. Inside the value a comment is text (#321), and one above the
    key governs the whole entry."""
    if cited < _fence_end(rows):
        while cited > 2 and not re.match(r"[^\s#-][^:]*:", rows[cited - 1]):
            cited -= 1
    return cited


def _joined(path: Path, rows: list[str], at: int, name: str, code: str,
            until: str, reason: str, yaml: bool) -> list[str] | None:
    """`rows` with the acknowledgement added to the directive already on the
    line above `at`, or None when there is none. A new line between that
    directive and the citation would put the citation out of its reach.

    Markdown holds two comments on one line. Elsewhere a comment runs to the
    end of its line, so the code joins the directive that is there, if it is
    the same kind with the same expiry; otherwise nothing is changed, and the
    caller refuses the site."""
    text = "".join(rows)
    above = [d for d in directives.find(path, text)
             if d.line == at - 1 and d.scope == directives.LINE]
    if not above:
        return None
    line = rows[at - 2].rstrip("\n")
    when = f" until {until}" if until else ""
    new = _comment(path, f"{name}: {code}{when} — {reason}", yaml)
    if new.startswith("<!--"):
        line += f" {new}"
    else:
        [d, *more] = above
        if more or d.name != name or (d.expires.isoformat() if d.expires
                                      else "") != until:
            return rows
        m = re.search(rf"{re.escape(name)}:(?P<args>[^\n—]*)(?:—(?P<why>.*))?$",
                      line)
        if m is None:
            return rows
        why = (m.group("why") or "").strip()
        why = why if why == reason else f"{why}; {code}: {reason}".lstrip("; ")
        line = (f"{line[:m.start()]}{name}: {', '.join((*d.args, code))}"
                f"{when} — {why}")
    return [*rows[:at - 2], f"{line}\n", *rows[at - 1:]]


def _acknowledges(path: Path, rows: list[str], name: str, code: str, at: int,
                  cited: list[int]) -> bool:
    """Whether the directive just written on line `at` is read as one, names
    `code` and reaches each cited line. A comment marker inside a docstring or a fenced
    block is text, and acknowledges nothing (#320); asking the parser that
    will read it is the one test that cannot disagree with it."""
    text = "".join(rows)
    found = [*directives.find(path, text, {name}),
             *directives.find_expired(path, text, {name})]
    return any(d.line == at and code in d.args and all(d.covers(n) for n in cited)
               for d in found)


def plan(code: str, docs=None, result=None) -> tuple[str, list[ref_status.Citation], str]:
    """(directive name, unacknowledged sites, why not) for one code.

    The refusal is the feature. Three states have no acknowledgement to write
    and each fails differently if one is written anyway: a document in force
    (the directive is a `stale-directives` finding the moment it lands), a code
    with no unexcused citation (it governs nothing), and a code already
    covered (a second one is noise). Naming which is what turns a silent no-op
    into a sentence."""
    docs = ref_status.load_docs() if docs is None else docs
    result = ref_status.scan(docs=docs) if result is None else result

    if code in result.cited:
        # Which citations of which documents are findings is the record's
        # own reported pattern now (ADR-167), and a pattern's row is
        # acknowledged in the file it stands on, by name.
        return "", [], (f"{code} names a document, and whether citing it is "
                        f"a finding is a reported pattern's to say — "
                        f"acknowledge that pattern's row with "
                        f"`pattern-ok: <pattern> {code} — <reason>` in the "
                        f"citing file")
    elif code in result.dangling:
        name, sites = ref_status.DANGLING_DIRECTIVE, result.dangling[code]
    else:
        return "", [], (f"{code} is not cited anywhere this record scans — "
                        f"nothing to acknowledge")

    loud = [c for c in sites if c.excused_by is None]
    if not loud:
        return "", [], (f"every citation of {code} is already acknowledged "
                        f"({len(sites)} site(s))")
    return name, loud, ""


def write(code: str, reason: str, scope: str = "line",
          until: str = "") -> list[str]:
    """Write the directive at each unacknowledged site. Returns what it wrote.

    `line` scope puts one directive directly above each citation, which is
    where an acknowledgement belongs: it is a claim about *that* sentence.
    `file` writes one per file instead, at the top, for a page whose whole
    subject is the retired thing — the blunt tool, and the report counts it as
    such.

    A site where a comment would not be read as one is refused by name, after
    the others are written."""
    if scope not in ("line", "file"):
        raise SystemExit(f"luria ack: unknown scope {scope!r} — "
                         f"write `line` or `file`")
    name, sites, refusal = plan(code)
    if refusal:
        raise SystemExit(f"luria ack: {refusal}")

    cfg = current()
    suffix = "-file" if scope == "file" else ""
    when = f" until {until}" if until else ""
    body = f"{name}{suffix}: {code}{when} — {reason}"
    written = []
    # Grouped by file and applied bottom-up, so an insertion never moves a
    # line number the scan already reported.
    by_file: dict[Path, list[int]] = {}
    for c in sites:
        by_file.setdefault(c.path, []).append(c.line)
    refused, blocked = [], []
    for path, lines in by_file.items():
        text = path.read_text(encoding="utf-8")
        rows = text.splitlines(keepends=True)
        fence = _fence_end(rows)
        places: dict[int, list[int]] = {}
        for line in sorted(set(lines)):
            at = (_file_scope_line(rows) if scope == "file"
                  else _line_scope_line(rows, line))
            places.setdefault(at, []).append(line)
        for at, cited in sorted(places.items(), reverse=True):
            indent = (_indent_of(rows[at - 1])
                      if scope == "line" and at <= len(rows) else "")
            comment = _comment(path, body, yaml=at < fence)
            joined = (_joined(path, rows, at, name, code, until, reason,
                              at < fence) if scope == "line" else None)
            if joined is not None:
                tried, on, reach = joined, at - 1, cited
            else:
                tried = [*rows[:at - 1], f"{indent}{comment}\n",
                         *rows[at - 1:]]
                on, reach = at, [n + 1 for n in cited]
            if _acknowledges(path, tried, name, code, on, reach):
                rows = tried
                written.append(f"{cfg.rel(path)}:{on}")
            elif joined is not None:
                blocked.append(f"{cfg.rel(path)}:{on}")
            else:
                refused += [f"{cfg.rel(path)}:{n}" for n in cited]
        if (after := "".join(rows)) != text:
            writes.write_text(path, after)
    if blocked:
        raise SystemExit(
            f"luria ack: {code} can't join the directive already at "
            f"{', '.join(blocked)}, which is of another kind or has another "
            f"expiry, and a line written below it would put the citation out "
            f"of its reach. Use `--scope file`, or edit the two by hand."
            + (f" Acknowledged: {', '.join(written)}." if written else "")
            + (f" Also refused, inside a string or a code block: "
               f"{', '.join(refused)}." if refused else ""))
    if refused:
        raise SystemExit(
            f"luria ack: no comment can go above the citation of {code} at "
            f"{', '.join(refused)} — it is inside a string or a code block, "
            f"where a comment is text and acknowledges nothing. Use `--scope "
            f"file`, or write `{name}-block:` above the definition or block "
            f"that holds it."
            + (f" Acknowledged the rest: {', '.join(written)}."
               if written else ""))
    return written


# ── The converse: a code whose document went Active ──────────────────────


def _head(text: str, ann: "ref_status.Annotation") -> "re.Match[str] | None":
    """The directive's `<name>[-scope]:` and its arguments, in the file.

    Searched from where the comment opens, because the parser's span starts
    at the comment and not at the name inside it. The arguments end where the
    parser ends them: at the reason's dash, the comment's close, or the line."""
    d = ann.directive
    return re.compile(
        rf"{re.escape(ann.kind)}(?:-block|-file)?:(?P<args>[^\n]*?)"
        r"(?=\s*(?:—|-->|\*/|$))", re.IGNORECASE | re.MULTILINE,
    ).search(text, d.span[0])


def _comment_extent(text: str, start: int) -> tuple[int, int]:
    """Where the comment holding the directive at `start` begins and ends:
    `directives.comment_extent`, the one reading of a comment's reach, or
    the rest of the line when no comment opens before it."""
    if (extent := directives.comment_extent(text, start)) is not None:
        return extent
    end = text.find("\n", start)
    return start, len(text) if end == -1 else end


def _without(text: str, begin: int, end: int) -> str:
    """`text` less one comment, and less its line(s) if nothing else was on
    them."""
    line_start = text.rfind("\n", 0, begin) + 1
    line_end = text.find("\n", end)
    line_end = len(text) if line_end == -1 else line_end + 1
    if not (text[line_start:begin] + text[end:line_end]).strip():
        return text[:line_start] + text[line_end:]
    head = text[:begin]
    if not text[end:line_end].strip():
        head = head.rstrip(" \t")
    return head + text[end:]


def _trim_one(text: str, ann: "ref_status.Annotation",
              settled: set[str]) -> str:
    m = _head(text, ann)
    if m is None:
        return text
    raw = m.group("args")
    tokens = [t for t in re.split(r"[,\s]+", raw) if t]
    kept = [t for t in tokens
            if not (codes := ref_status._codes(t)[0]) or not codes <= settled]
    if not any(ref_status._codes(t)[0] for t in kept):
        return _without(text, *_comment_extent(text, m.start()))
    sep = ", " if "," in raw else " "
    lead = raw[:len(raw) - len(raw.lstrip())] or " "
    # An expiry is `until <date>`, two tokens that must stay one phrase.
    body = sep.join(kept).replace(f"until{sep}", "until ")
    return text[:m.start("args")] + lead + body + text[m.end("args"):]


def _survey() -> None:
    """Every row an acknowledgement could take, with its sites — the report
    this command exists to be written from, printed where it is about to be
    used rather than in a file somebody has to go and open."""
    docs = ref_status.load_docs()
    result = ref_status.scan(docs=docs)
    cfg = current()
    rows = 0
    for label, codes in (
            ("resolves to no document", [c for c, _, _ in
                                         ref_status.dangling(result, docs)]),
            ("not minted here", [c for c, _, _ in
                                 ref_status.dangling(result, docs, temps=True)])):
        for code in codes:
            _, sites, _ = plan(code, docs, result)
            rows += 1
            print(f"{code} — {label}, {len(sites)} unacknowledged site(s)")
            for c in sites:
                print(f"    {cfg.rel(c.path)}:{c.line}")
    if not rows:
        print("nothing to acknowledge — every citation is accounted for")
    else:
        print("\nluria ack <CODE> --reason \"...\" writes the directive at "
              "each site above.", file=sys.stderr)


def run(code: str = "", reason: str = "", scope: str = "line",
        until: str = "") -> None:
    """Write an acknowledgement directive for `code` at every site the scan
    reports unacknowledged, with `reason` as its justification.

    Called with no code, prints what could be acknowledged and writes nothing.
    `scope` is `line` (one directive per citation, the default) or `file` (one
    per file). `until` gives the directive an expiry, after which every check
    behaves as though it were never written."""
    if not code:
        _survey()
        return
    if not reason:
        raise SystemExit(
            "luria ack: --reason is required. The code is read from the scan; "
            "the reason is the part only you can supply, and a directive "
            "without one vouches for nothing.")
    written = write(code, reason, scope, until)
    for where in written:
        print(f"acknowledged {code} at {where}")
    print(f"wrote {len(written)} directive(s)")


if __name__ == "__main__":
    import fire
    fire.Fire(run)
