# scripts/docs_to_record.py
"""Move a hand-written docs page into the record as a DOC document.

    python scripts/docs_to_record.py docs/quickstart.md [docs/adopting.md ...]

Each page becomes `record/docs.d/DOC-NNN.md`, numbered after the last one,
with `path:` naming the file it came from: mantle's `documents` binding
writes it back there (views.yaml `files.docs`). The page's `# Heading` is
the document's title. Its relative links are rebased from the page's frame
to the document's, so mantle, rebasing them back, writes the links the page
had; a link to another page moved in the same run is retargeted at that
page's document, so it is a citation of it and mantle lands it on the file
the document is written to, wherever that moves. Committed, not run once and deleted (docs/importing.md): what it
decides is reviewable here.
"""
from __future__ import annotations

import posixpath
import re
from pathlib import Path

import fire
import yaml

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "record" / "docs.d"
LINK = re.compile(r"(!?\[[^\]]*\]\()([^)\s]+)(\))")
EXTERNAL = re.compile(r"^(?:[#/]|[A-Za-z][A-Za-z0-9+.-]*:)")
# A link first, so a code span in its label does not hide its target; then a fenced block, a code span
# or a comment, which are text (mantle's references.js reads a body the same way).
FENCE = re.compile(r"(!?\[[^\]\n]*\]\([^)\s]+\))|(^ {0,3}(```|~~~)[^\n]*\n[\s\S]*?^ {0,3}\3[^\n]*$)"
                   r"|(`+)[^`]*?\4|<!--[\s\S]*?-->", re.M)


def rebased(text: str, source: str, dest: str, moved: dict[str, str] | None = None) -> str:
    """`text`'s relative link targets, written from `source`'s directory, as written from `dest`'s, a
    target in `moved` (page → document) as its document; fenced blocks, code spans and comments as
    they are."""
    moved = moved or {}
    src, out = posixpath.dirname(source), posixpath.dirname(dest)

    def one(m: re.Match) -> str:
        target = m.group(2)
        if EXTERNAL.match(target):
            return m.group(0)
        path, sep, frag = target.partition("#")
        full = posixpath.normpath(posixpath.join(src, path))
        full = moved.get(full, full)
        return f"{m.group(1)}{posixpath.relpath(full, out)}{sep}{frag}{m.group(3)}"

    parts, at = [], 0
    for m in FENCE.finditer(text):
        if m.group(1) is not None:
            continue
        parts += [LINK.sub(one, text[at:m.start()]), m.group(0)]
        at = m.end()
    return "".join(parts + [LINK.sub(one, text[at:])])


def _next() -> int:
    numbers = [int(m.group(1)) for p in DIR.glob("DOC-*.md") if (m := re.fullmatch(r"DOC-(\d+)\.md", p.name))]
    return max(numbers, default=0) + 1


def convert(*pages: str) -> None:
    DIR.mkdir(parents=True, exist_ok=True)
    first_number = _next()
    rels = [Path(p).as_posix() for p in pages]
    codes = {rel: f"DOC-{first_number + i:03d}" for i, rel in enumerate(rels)}
    moved = {rel: f"record/docs.d/{code}.md" for rel, code in codes.items()}
    for rel in rels:
        text = (ROOT / rel).read_text(encoding="utf-8")
        first, _, body = text.partition("\n")
        if not first.startswith("# "):
            raise SystemExit(f"{rel}: the first line is not its `# Title`")
        title = first[2:].strip()
        code = codes[rel]
        n = int(code.split("-")[1])
        dest = moved[rel]
        meta = yaml.safe_dump({"number": n, "status": "Active", "title": title, "path": rel},
                              sort_keys=False, allow_unicode=True, width=1000)
        (ROOT / dest).write_text(f"---\n{meta}---\n\n# {code}: {title}\n{rebased(body, rel, dest, moved)}",
                                 encoding="utf-8")
        print(f"{rel} -> {dest}")


if __name__ == "__main__":
    fire.Fire(convert)
