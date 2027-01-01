#!/usr/bin/env python3
"""Fragment collection — assembling a narrative view from per-contribution files.

A single long file that every substantial contribution appends to is a reliable
merge-conflict generator: two branches that touch nothing else in common still
collide at the bottom of it, and so does every rebase onto a main that has
collected since. That is [DP-2](../docs/design-principles.md#dp-2), and the fix
is structural — each contribution owns a fragment nobody else writes, and the
shared file becomes a VIEW assembled on a cadence.

A fragment directory assembles in one of two shapes (ADR-028), declared in
`fragments`:

- **append** (the default) — the narrative shape: bodies oldest-first,
  inserted before the marker, so the marker stays at the end and the log reads
  top-down.
- **changelog** — the release shape: each collection is one batch under a
  `## <date>` heading, inserted right after the marker so the newest batch
  reads first, fragments newest-first within it. A batch of only stubs emits
  nothing — no empty date heading to accumulate.

A fragment that wants `### Added` / `### Fixed` sections carries them in its
body, and the batch keeps them per-contribution rather than merging across
fragments the way scriv did. One heading is the exception: every fragment's
`### Breaking` section is lifted into a single `### Breaking` that opens the
batch, newest first, because a reader moving a record across a release reads
that and nothing else first (#464).

**A release is a collection point.** `--version 2.3.0` heads the batch
`## 2.3.0 — <date>` instead of the date alone, and writes the heading even
over a batch of stubs ("No user-facing changes."), so the changelog has a
section for every version. `--at 2.3.0` collects only the fragments the tag's
tree holds, leaving what merged after it for the next batch. `--date` dates
the section by the release rather than by the run. A version the
view already has a section for is not collected again, so a re-run release
job adds nothing. `luria release-notes` reads the section back out for the
release page.

    luria collect                    # collect every fragment directory
    luria collect --dir record/changelog.d   # just one
    luria collect --commit           # collect and commit (CI mode)
    luria collect --version 2.3.0 --at 2.3.0 --commit   # at a release

Fragments are ordered by when they were COMMITTED (first commit that added the
file), not filename order: a log reads chronologically, and a fragment's name
is not required to sort that way — `luria new` stamps timestamped names now,
but an explicitly `--name`d fragment still sorts arbitrarily, and commit time
is the truth either way. Uncommitted fragments sort last, by filename — which
is what you want locally, where the fragment you just wrote is the newest
thing.

That ordering is the weak point, and it is why a *journal* is not collected:
commit order is not authoring order, and a rebase can change it. A journal
carries the timestamp in the entry itself, so nothing has to be reconstructed
(ADR-020). This collector is right where the view is genuinely append-only —
the changelog — and wrong where the entries are dated observations.
"""

import re
import subprocess
import sys
from pathlib import Path

from .config import current
from . import writes

TEMPLATE_NAME = "_template.md"
# Collected entries are inserted immediately BEFORE this marker, so the marker
# stays at the end of the file and each batch lands after the previous one.
# (scriv inserts AFTER its marker because a changelog is newest-first; a
# narrative log is oldest-first, so the anchor works the other way round.)
MARKER = "<!-- luria-insert-here -->"
# Recognised too, so a project already using scriv's or strata-g's marker
# doesn't have to rename anything to adopt this collector.
MARKERS = (MARKER, "<!-- devlog-insert-here -->", "<!-- scriv-insert-here -->")

# A fragment whose only content is HTML comments — the stub convention
# (ADR-002), meaning "deliberately nothing to say here". It exists so that
# "every contribution files a fragment" can stay an enforceable rule even when
# the honest answer is "nothing a reader would notice".
_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)


def is_stub(body: str) -> bool:
    """True when a fragment carries no prose — only comments and whitespace."""
    return not _COMMENT_RE.sub("", body).strip()


def find_marker(text: str) -> str | None:
    return next((m for m in MARKERS if m in text), None)


# A version section's heading: `## 2.3.0 — 2026-12-21`. `release_notes`
# reads the version back as the heading's first word, so this is the one
# place the shape is written (DP-004).
VERSION_SEP = " — "
NOTHING = "No user-facing changes."
BREAKING = "### Breaking"


def heading(date: str, version: str = "") -> str:
    return f"{version}{VERSION_SEP}{date}" if version else date


def _split_breaking(body: str) -> tuple[str, str]:
    """`body` without its `### Breaking` sections, and their contents. A
    section runs to the next heading of level three or above."""
    kept, lifted, inside = [], [], False
    for line in body.split("\n"):
        if line.strip() == BREAKING:
            inside = True
            continue
        if inside and re.match(r"#{1,3} ", line):
            inside = False
        (lifted if inside else kept).append(line)
    return "\n".join(kept).strip(), "\n".join(lifted).strip()


def collect(view_text: str, bodies: list[str], style: str = "append",
            date: str = "", version: str = "") -> str:
    """Assemble `bodies` (oldest first) into `view_text` at the insert marker,
    in the declared `style` (ADR-028).

    Pure — the CLI does the I/O. Raises if the marker is missing rather than
    guessing where the entries belong: silently appending to the wrong place in
    a long narrative is worse than failing (DP-1). A batch of only stubs
    changes nothing — in the changelog style that is what keeps an empty
    `## <date>` heading from accumulating per quiet collection.
    """
    marker = find_marker(view_text)
    if marker is None:
        raise ValueError(
            f"no insert marker — add {MARKER} where collected entries belong")
    real = [b.strip() for b in bodies if not is_stub(b)]
    if not real and not (version and style == "changelog"):
        return view_text
    head, _, tail = view_text.partition(marker)
    if style == "changelog":
        split = [_split_breaking(b) for b in reversed(real)]
        breaking = [lifted for _, lifted in split if lifted]
        entries = [kept for kept, _ in split if kept]
        if breaking:
            entries.insert(0, BREAKING + "\n\n" + "\n\n".join(breaking))
        block = (f"## {heading(date, version)}\n\n"
                 + ("\n\n".join(entries) or NOTHING))
        tail = tail.lstrip("\n")
        return f"{head}{marker}\n\n{block}" + ("\n\n" + tail if tail else "\n")
    block = "\n\n".join(real)
    return f"{head.rstrip()}\n\n{block}\n\n{marker}{tail}"


def _added_at(path: Path) -> tuple[int, str]:
    """Sort key: commit time the fragment was added, then filename.

    Uncommitted fragments get a sentinel that sorts last — locally, the entry
    you just wrote is the newest thing in the batch.
    """
    try:
        out = subprocess.run(
            ["git", "log", "--diff-filter=A", "--format=%ct", "-1", "--", str(path)],
            cwd=current().root, capture_output=True, text=True, check=True,
        ).stdout.strip()
        if out:
            return (int(out), path.name)
    except (subprocess.CalledProcessError, ValueError, OSError):
        pass
    return (sys.maxsize, path.name)


def fragment_paths(fragment_dir: Path, at: str = "") -> list[Path]:
    """The fragments in `fragment_dir`, oldest first — only those the tree
    of the git ref `at` holds, when given."""
    if not fragment_dir.is_dir():
        return []
    paths = (p for p in fragment_dir.glob("*.md") if p.name != TEMPLATE_NAME)
    if at:
        held = _held_at(fragment_dir, at)
        paths = (p for p in paths if p.name in held)
    return sorted(paths, key=_added_at)


def _held_at(fragment_dir: Path, ref: str) -> set[str]:
    root = current().root
    if not _is_ref(ref):
        raise SystemExit(f"luria collect: --at {ref} names no commit")
    done = subprocess.run(
        ["git", "ls-tree", "--name-only",
         f"{ref}:{fragment_dir.relative_to(root).as_posix()}"],
        cwd=root, capture_output=True, text=True)
    # A failure on a real commit is the directory missing from its tree:
    # nothing had been filed there by then.
    return set(done.stdout.split()) if done.returncode == 0 else set()


def _is_ref(ref: str) -> bool:
    return subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"],
        cwd=current().root, capture_output=True).returncode == 0


def version_text(version, command: str) -> str:
    """`version` as written. Fire reads `2.30` as the number 2.3, and a
    section filed under that would name another release, so a number is
    refused rather than converted (DP-001)."""
    if isinstance(version, (int, float)) and not isinstance(version, bool):
        raise SystemExit(
            f"luria {command}: the version was read as the number {version}, "
            f"which may not be how the tag is spelled — quote it so it stays "
            f"text: --version '\"<tag>\"'")
    return str(version or "")


def has_version(view_text: str, version: str) -> bool:
    return any(line.startswith("## ") and line[3:].split(" ", 1)[0] == version
               for line in view_text.splitlines())


def collect_dir(name: str, fragment, version: str = "", at: str = "",
                date: str = "") -> int:
    """Collect one fragment directory into its view. Returns the count."""
    import datetime as dt
    cfg = current()
    paths = fragment_paths(cfg.root / name, at)
    release = bool(version) and fragment.style == "changelog"
    if not paths and not release:
        return 0
    if "fragments" in cfg.inherited:
        # Collecting deletes what it reads, so it needs a declaration, not a
        # default: a `record/changelog.d` that exists for some other reason
        # is not a request to consume it (#136). The default still applies
        # everywhere else (ADR-047); only the destructive step asks
        # (ADR-tmpky7q2).
        raise SystemExit(
            f"luria collect: {name}/ is Luria's shipped default, not a "
            f"fragment directory luria.yaml declares, and collecting deletes "
            f"the {len(paths)} file(s) in it — to collect it, declare it:\n"
            f"  fragments:\n    {name}: {fragment.target}")
    view = cfg.root / fragment.target
    if not view.exists():
        # Refused, not created: where the entries go is a choice about the
        # file — its heading, what sits above the marker — and `luria init`
        # is what makes it. A traceback here was the first thing a fresh
        # record met (#331).
        raise SystemExit(
            f"luria collect: {fragment.target} does not exist, so {name}/ "
            f"has nowhere to collect into — `luria init` writes it, or "
            f"create it with a {MARKER} line where entries belong")
    text = view.read_text(encoding="utf-8")
    if release and has_version(text, version):
        print(f"{fragment.target} already has a {version} section; "
              f"nothing collected from {name}.")
        return 0
    try:
        assembled = collect(text,
                            [p.read_text(encoding="utf-8") for p in paths],
                            style=fragment.style,
                            date=date or dt.date.today().isoformat(),
                            version=version if release else "")
    except ValueError as why:
        raise SystemExit(f"luria collect: {fragment.target}: {why}") from None
    writes.write_text(view, assembled)
    for p in paths:
        writes.unlink(p)
    print(f"Collected {len(paths)} fragment(s) from {name} "
          f"into {fragment.target}" + (f" as {version}" if release else "")
          + ".")
    return len(paths) or 1


def run(dir: str = None, commit: bool = False, version: str = "",
        at: str = "", date: str = "") -> None:
    """Assemble fragment directories into their views — all of them, or just
    --dir. --commit stages and commits the result (CI mode). At a release,
    --version heads the changelog batch with the version (written even when
    nothing user-facing was filed) and --at collects only the fragments the
    tree of that git ref holds. --date YYYY-MM-DD dates the batch, today
    by default."""
    cfg = current()
    wanted = {dir: cfg.fragments[dir]} if dir else cfg.fragments
    version = version_text(version, "collect")
    at, date = str(at or ""), str(date or "")
    if date and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        raise SystemExit(f"luria collect: --date {date} is not YYYY-MM-DD")
    total = sum(collect_dir(name, frag, version, at, date)
                for name, frag in wanted.items())
    if not total:
        print("No fragments to collect.")
        return

    if commit:
        subprocess.run(["git", "add", "-A"], cwd=cfg.root, check=True)
        if subprocess.run(["git", "diff", "--staged", "--quiet"],
                          cwd=cfg.root).returncode == 0:
            print("Nothing to commit.")
            return
        subject = (f"docs: collect fragments for {version}" if version
                   else "docs: collect fragments")
        subprocess.run(["git", "commit", "-m", f"{subject} [skip ci]"],
                       cwd=cfg.root, check=True)


if __name__ == "__main__":
    import fire
    fire.Fire(run)
