# luria/comment_rehome.py
"""Comments put back above the key they explain, after a rewrite moved keys.

People write a comment above the key it explains. ruamel files it under the
key BEFORE it, as that key's trailing comment, so a structural rewrite that
deletes or moves a key takes its neighbour's comment along, and leaves the
moved key's own comment behind, above whatever now follows. Both are silent:
the YAML is right and the reasoning sits over the wrong declaration or is
gone.

`rehome` works on the text, not the tree. Each run of full-line comments in
the original is read as belonging to the key on the line after it. In the
rewritten text, a run found anywhere but above that key's new place is
removed and written above it. A key that was moved is found through `place`,
the rewrite's own account of where an old path went. The same words above
the same key twice (a field copied across schemes) are written once. A
trailing `# comment` on a key's line moves with the key the same way. What
cannot be placed is returned, so the caller can say so."""
from __future__ import annotations

import re
from collections.abc import Callable

from . import yaml_edit

KeyPath = tuple[str, ...]
_INLINE = re.compile(r"\s+(#.*)$")


def _comment(line: str) -> bool:
    return line.strip().startswith("#")


def _keys(text: str) -> tuple[dict[int, tuple[KeyPath, int]], dict[KeyPath, tuple[int, int]]]:
    """Line -> (path, column), and path -> (line, column). A line holding
    a flow mapping (`tags: {many: true}`) is its outermost key's line."""
    by_line, by_path = {}, {}
    for path, line, col in yaml_edit.keys(yaml_edit.load(text)):
        by_line.setdefault(line, (path, col))
        by_path[path] = (line, col)
    return by_line, by_path


def _runs(lines: list[str], by_line) -> list[tuple[int, int, KeyPath | None]]:
    """(start, end, key) for each run of full-line comments, blank lines
    inside it included, with the key on the next non-blank line."""
    out, i, n = [], 0, len(lines)
    while i < n:
        if not _comment(lines[i]):
            i += 1
            continue
        start, last = i, i
        k = i + 1
        while k < n:
            if _comment(lines[k]):
                last = k
            elif lines[k].strip():
                break
            k += 1
        key = by_line.get(k, (None, 0))[0] if k < n else None
        out.append((start, last + 1, key))
        i = last + 1
    return out


def _segments(lines: list[str], start: int, end: int,
              known: set[tuple[str, ...]]) -> list[tuple[int, int, tuple[str, ...]]]:
    """A run split into the original blocks it is made of, longest first.
    Lines matching no original block are left out, and so left alone."""
    out, i = [], start
    while i < end:
        found = None
        for j in range(end, i, -1):
            text = tuple(ln.strip() for ln in lines[i:j])
            if text in known:
                found = (i, j, text)
                break
        if found:
            out.append(found)
            i = found[1]
        else:
            i += 1
    return out


def _inline(line: str) -> str:
    """The trailing comment on a key's line, outside any quotes."""
    m = _INLINE.search(line)
    if not m or line[:m.start()].count('"') % 2 or line[:m.start()].count("'") % 2:
        return ""
    return m.group(1)


def rehome(old: str, new: str,
           place: Callable[[KeyPath], KeyPath | None]) -> tuple[str, list[str]]:
    """`new` with every comment of `old` above the key it explained there,
    or where `place` says that key went; and the comments it could not put
    anywhere."""
    old_lines, lines = old.splitlines(), new.splitlines()
    old_keys, _ = _keys(old)
    new_keys, new_paths = _keys(new)

    def target(path: KeyPath) -> KeyPath | None:
        if path in new_paths:
            return path
        moved = place(path)
        while moved and moved not in new_paths:
            moved = moved[:-1]
        return moved or None

    want: dict[KeyPath, list[tuple[str, ...]]] = {}
    lost: list[str] = []
    for start, end, key in _runs(old_lines, old_keys):
        if key is None:
            continue
        text = tuple(ln.strip() for ln in old_lines[start:end])
        where = target(key)
        if where is None:
            lost += [t for t in text if t]
        elif text not in want.setdefault(where, []):
            want[where].append(text)
    known = {t for texts in want.values() for t in texts}

    drop: set[int] = set()
    have: dict[KeyPath, set[tuple[str, ...]]] = {}
    for start, end, key in _runs(lines, new_keys):
        for s, e, text in _segments(lines, start, end, known):
            if key is not None and text in want.get(key, ()) \
                    and text not in have.setdefault(key, set()):
                have[key].add(text)
            else:
                drop.update(range(s, e))

    add: dict[int, list[str]] = {}
    for where, texts in want.items():
        missing = [t for t in texts if t not in have.get(where, set())]
        if not missing:
            continue
        line, col = new_paths[where]
        pad = " " * col
        block: list[str] = []
        if line > 0 and _comment(lines[line - 1]) and line - 1 not in drop:
            block.append(pad + "#")
        for n, text in enumerate(missing):
            if n:
                block.append(pad + "#")
            block += [pad + t if t else "" for t in text]
        add[line] = block

    for line_no, (path, _) in old_keys.items():
        note = _inline(old_lines[line_no])
        if not note:
            continue
        where = target(path)
        if where is None:
            lost.append(note)
            continue
        at = new_paths[where][0]
        if _inline(lines[at]) == note:
            continue
        if _inline(lines[at]):
            lost.append(note)
        else:
            lines[at] = f"{lines[at]}  {note}"

    out: list[str] = []
    for i, line in enumerate(lines):
        out += add.get(i, [])
        if i not in drop:
            out.append(line)
    return "\n".join(out) + ("\n" if new.endswith("\n") else ""), lost
