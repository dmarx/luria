# luria/release_notes.py
"""A version's changelog section, for the release page (#464).

The release notes were GitHub's generated pull-request list: it names every
change and marks none as breaking, and it links no how-to. A record moving
across the release learned what broke from a load error. The changelog
already says it, once `luria collect --version` writes a section per
release with the `### Breaking` sections first. So the notes are that
section, read back out of the view rather than assembled a second time from
the fragments (DP-004).

A release page is not the repository tree, so the section's relative links
are made absolute against `--link-base`, the release's tree on the forge
(`https://github.com/OWNER/REPO/blob/TAG/`). A link resolves from the
changelog's own directory, as it does in the file.

`--body FILE` splices the notes into an existing release body: placed
first, between markers, so the forge's own list stays below them and a
re-run replaces the notes instead of stacking a second copy.

    luria release-notes 2.3.0 --link-base https://github.com/o/r/blob/2.3.0/
    luria release-notes 2.3.0 --body body.md   # the body, notes spliced in
"""
from __future__ import annotations

import posixpath
import re
from pathlib import Path

from .collect import has_version, version_text
from .config import current

START = "<!-- luria-release-notes -->"
END = "<!-- /luria-release-notes -->"

_LINK = re.compile(r"\]\(([^)\s]+)\)")
_ABSOLUTE = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|#|/)", re.I)


def section(view_text: str, version: str) -> str | None:
    """The body of `version`'s section: from its `## VERSION ...` heading to
    the next `## ` heading, stripped; None when the view has none."""
    if not has_version(view_text, version):
        return None
    out, inside = [], False
    for line in view_text.splitlines():
        if line.startswith("## "):
            if inside:
                break
            inside = line[3:].split(" ", 1)[0] == version
            continue
        if inside:
            out.append(line)
    return "\n".join(out).strip()


def absolutize(text: str, base: str, frame: str = "") -> str:
    """`text` with every relative link target resolved from `frame` (the
    changelog's directory, relative to the repository root) and prefixed
    with `base`."""
    base = base if base.endswith("/") else base + "/"

    def resolve(m: re.Match) -> str:
        target = m.group(1)
        if _ABSOLUTE.match(target):
            return m.group(0)
        path, hash_, anchor = target.partition("#")
        joined = posixpath.normpath(posixpath.join(frame or ".", path))
        joined = "" if joined == "." else joined
        return f"]({base}{joined}{hash_}{anchor})"
    return _LINK.sub(resolve, text)


def splice(body: str, notes: str) -> str:
    """`body` with `notes` between the markers: replacing an earlier copy,
    or placed first, above what the body already says."""
    block = f"{START}\n{notes.strip()}\n{END}"
    if START in body and END in body:
        head, _, rest = body.partition(START)
        _, _, tail = rest.partition(END)
        return f"{head}{block}{tail}"
    return f"{block}\n\n{body.lstrip()}" if body.strip() else block


def run(version: str, link_base: str = "", body: str = "") -> None:
    """Print VERSION's changelog section as release notes: from every
    changelog-style fragment view that has one, relative links made absolute
    against --link-base. With --body FILE, print that release body with the
    notes spliced in first instead."""
    cfg = current()
    version = version_text(version, "release-notes")
    views = [Path(f.target).as_posix() for f in cfg.fragments.values()
             if f.style == "changelog"]
    if not views:
        raise SystemExit(
            "luria release-notes: no fragment directory collects in the "
            "`changelog` style, so no view has version sections")
    parts = []
    for target in views:
        path = cfg.root / target
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        found = section(text, version)
        if found is None:
            continue
        frame = path.parent.relative_to(cfg.root).as_posix()
        parts.append(absolutize(found, link_base, frame) if link_base
                     else found)
    if not parts:
        raise SystemExit(
            f"luria release-notes: {', '.join(views)} has no {version} "
            f"section — `luria collect --version {version}` writes it")
    notes = "\n\n".join(parts)
    if body:
        print(splice(Path(body).read_text(encoding="utf-8"), notes))
    else:
        print(notes)


if __name__ == "__main__":
    import fire
    fire.Fire(run)
