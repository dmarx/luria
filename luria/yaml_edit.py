#!/usr/bin/env python3
"""Editing a config document without destroying it.

Three commands rewrite a config a person wrote: `luria init` adds a scheme,
`luria upgrade` wires up a field, `luria migrate` renames one. All three have
the same requirement and it is not the obvious one — the edit has to be
*structural*, and the comments have to survive.

Neither obvious tool does both. `OmegaConf.merge` composes values correctly
and drops every comment, which is right for building a config out of defaults
and wrong for editing one on disk. Line surgery keeps the comments and gets
the structure wrong: YAML nests by indentation, so an indented block appended
to a document attaches to whatever the last top-level key happens to be, and a
bare `FXL:` occurs under `schemes:` and under every `remotes.<R>.schemes:`.
Both failures are silent (ADR-098).

`ruamel.yaml` in round-trip mode does both, so these are the four operations
the commands need and the only place that knows how a config is edited.
"""

from __future__ import annotations

import io
import json
from collections import Counter
from collections.abc import Iterator
from typing import Any, NamedTuple

from ruamel.yaml import YAML
from ruamel.yaml.comments import CommentedMap, CommentedSeq


def _rt() -> YAML:
    yaml = YAML()
    yaml.preserve_quotes = True
    # Never wrap. ruamel and PyYAML break long scalars in different places,
    # so a width would make every edit rewrap somebody's blurbs; with no
    # width the emitter is idempotent, and the configs in this repo are
    # written in the shape it emits.
    yaml.width = 1 << 30
    return yaml


class Indent(NamedTuple):
    """How a document is indented: a nested mapping's columns past its key,
    a list's dash past its key, and an item's text past the dash."""
    mapping: int = 2
    dash: int = 0
    item: int = 2


#: Where `load` leaves the document's indentation for `dump` to find.
_INDENT = "_luria_indent"


def load(text: str) -> Any:
    data = _rt().load(text) or {}
    if isinstance(data, CommentedMap):
        setattr(data, _INDENT, indentation(data))
    return data


def dump(data: Any) -> str:
    """The document as text, in the indentation it was loaded with (#523).
    A file that mixes several comes out in the one it uses most, since the
    emitter knows one for the whole document."""
    style = getattr(data, _INDENT, Indent())
    yaml = _rt()
    yaml.indent(mapping=style.mapping, sequence=style.dash + style.item,
                offset=style.dash)
    buf = io.StringIO()
    yaml.dump(data, buf)
    return buf.getvalue()


def indentation(data: Any) -> Indent:
    """The indentation `data` was written in, by majority of what it nests."""
    seen: dict[str, Counter[int]] = {k: Counter() for k in Indent._fields}
    stack = [data]
    while stack:
        node = stack.pop()
        if isinstance(node, CommentedSeq):
            stack.extend(node)
        if not isinstance(node, CommentedMap) or node.fa.flow_style():
            continue
        for key, value in node.items():
            at_ = node.lc.data.get(key) if node.lc.data else None
            stack.append(value)
            if at_ is None or not value or getattr(
                    value, "fa", None) is None or value.fa.flow_style():
                continue
            if isinstance(value, CommentedMap) and value.lc.data:
                first = next(iter(value.lc.data.values()))
                seen["mapping"][first[1] - at_[1]] += 1
            elif isinstance(value, CommentedSeq) and value.lc.data:
                dash = value.lc.col
                seen["dash"][dash - at_[1]] += 1
                seen["item"][value.lc.data[0][1] - dash] += 1
    return Indent(**{k: n.most_common(1)[0][0] for k, n in seen.items() if n})


def scalar(value: Any) -> str:
    """`value` as one YAML scalar on one line, for frontmatter written as
    text. Python's `repr` was used for this and is YAML only by luck: a
    string holding both kinds of quote comes out escaped with a backslash,
    which a single-quoted YAML scalar does not read (#522)."""
    if not isinstance(value, str):
        return repr(value)
    if value.isprintable():
        return "'" + value.replace("'", "''") + "'"
    return json.dumps(value)          # a YAML double-quoted scalar


def at(data: Any, path: tuple[str, ...]) -> Any | None:
    """The mapping at `path`, or None if the document has no such place."""
    node = data
    for key in path:
        if not isinstance(node, dict) or key not in node:
            return None
        node = node[key]
    return node if isinstance(node, dict) else None


def ensure(data: Any, path: tuple[str, ...]) -> Any:
    """The mapping at `path`, creating the empty ones on the way."""
    node = data
    for key in path:
        if key not in node or not isinstance(node[key], dict):
            node[key] = {}
        node = node[key]
    return node


def merge_into(data: Any, extra: dict, path: tuple[str, ...] = ()) -> Any:
    """Fold `extra` into the document at `path`, keeping what is there.

    A deep merge rather than an assignment: setting `schemes` to a new mapping
    would silently drop every scheme the file already declared."""
    def _deep(into: Any, more: dict) -> None:
        for key, value in more.items():
            if isinstance(value, dict) and isinstance(into.get(key), dict):
                _deep(into[key], value)
            else:
                into[key] = value
    _deep(ensure(data, path) if path else data, extra)
    return data


def delete(parent: Any, key: str) -> None:
    """Delete `key` from `parent`, keeping the comment lines written under
    its value. ruamel holds a comment on the key above it, so a bare `del`
    takes with it a comment written about the key that follows."""
    if key not in parent:
        return
    keys = list(parent)
    at_ = keys.index(key)
    held = parent.ca.items.get(key)
    token = held[2] if held and len(held) > 2 else None
    del parent[key]
    if token is None or not token.value.lstrip(" ").lstrip("\n").strip():
        return
    # Only the comment lines: the token opens with the end of the deleted
    # key's own line, which the key before already ends with.
    lines = token.value.split("\n", 1)
    comment = lines[1] if len(lines) > 1 and not lines[0].strip() else token.value
    if at_ == 0:
        # Above the mapping's first key now: ruamel keeps that on the key.
        first = next(iter(parent), None)
        if first is None:
            return
        indent = " " * max(token.start_mark.column, 0)
        text = "".join(f"{indent}{line.strip()}\n" for line in comment.splitlines() if line.strip())
        before = parent.ca.items.setdefault(first, [None, [], None, None])
        from ruamel.yaml.tokens import CommentToken
        from ruamel.yaml.error import CommentMark
        before[1] = (before[1] or []) + [CommentToken(text, CommentMark(0), None)]
        return
    # After the key before it, descending to its last entry when its value
    # is itself a mapping: the comment's line follows that entry.
    owner, last = parent, keys[at_ - 1]
    while isinstance(owner[last], dict) and len(owner[last]):
        owner = owner[last]
        last = list(owner)[-1]
    slot = owner.ca.items.setdefault(last, [None, None, None, None])
    while len(slot) < 3:
        slot.append(None)
    if slot[2] is None:
        from ruamel.yaml.tokens import CommentToken
        from ruamel.yaml.error import CommentMark
        slot[2] = CommentToken("\n" + comment, CommentMark(0), None)
    else:
        slot[2].value = slot[2].value + comment


def rename_key(data: Any, path: tuple[str, ...], old: str, new: str) -> bool:
    """Rename one key of the mapping at `path`, in place, keeping its order.

    In place because order is content in a config a person reads, and because
    the comments attached to the key belong to it rather than to its position.
    Returns whether anything was renamed."""
    node = at(data, path)
    if node is None or old not in node or new in node:
        return False
    # Rebuild the mapping in order, swapping the one key, so the renamed entry
    # stays where its author put it.
    items = [(new if k == old else k, v) for k, v in node.items()]
    for key in list(node):
        del node[key]
    for key, value in items:
        node[key] = value
    return True


def set_block(parent: Any, key: str, value: Any, before: str = "",
              indent: int = 2) -> None:
    """Add `key: value` to `parent`, with `before` as the comment above it.

    The comment goes through ruamel rather than into the text, so it lands
    above the key wherever the key lands — which is the whole difference
    between a generated block and a generated block in the right place."""
    parent[key] = value
    if before:
        parent.yaml_set_comment_before_after_key(key, before=before,
                                                 indent=indent)


def keys(data: Any, path: tuple[str, ...] = ()) -> Iterator[tuple[tuple[str, ...], int, int]]:
    """(path, line, column) for every mapping key, in document order.

    Zero-based, as ruamel records them."""
    if not isinstance(data, dict):
        return
    where = getattr(getattr(data, "lc", None), "data", None) or {}
    for key, value in data.items():
        if key not in where:
            continue
        here = path + (str(key),)
        yield here, where[key][0], where[key][1]
        yield from keys(value, here)


def span(data: Any, path: tuple[str, ...]) -> tuple[int, int | None] | None:
    """The half-open line range the entry at `path` occupies, or None.

    From its own line to the line the next entry at or outside its
    indentation starts on; `None` for the end means the end of the document.
    Line numbers rather than a subtree because the callers that need this
    are rewriting the *text* and need to know which lines are whose."""
    found: tuple[int, int] | None = None
    for here, line, col in keys(data):
        if found is not None and col <= found[1]:
            return found[0], line
        if here == path:
            found = (line, col)
    return (found[0], None) if found else None
