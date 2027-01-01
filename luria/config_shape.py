# luria/config_shape.py
"""The shape of `luria.yaml`, checked before anything reads it (#330).

The loader indexes into the config as it goes, so a table of the wrong shape
used to surface wherever it was first read: a scheme with no `dir` was
`KeyError: 'dir'`, with nothing naming the scheme. Each refusal here names
the key and what to write (DP-001).

Only the outline: that a table is a table, and that an entry which files
documents says where. What a key may *say* is checked by what reads it.

A table written with nothing under it is an empty one, which is how every
entry commented out reads. For a family that declares none (ADR-047), and
for a settings table it sets nothing.
"""

from __future__ import annotations

#: The paths an entry cannot do without.
REQUIRED = {"schemes": ("dir",), "journals": ("dir", "output")}

#: The families whose every entry is a table. A pattern, role or bundle has
#: a short form, which its own reader checks; a fragment's is its file.
TABLED = ("schemes", "journals", "remotes", "chains", "vocabularies")

#: Tables with no shipped default to be known by.
UNSHIPPED = ("vocabularies", "relations", "fields")


def _said(value: object) -> str:
    if value is None:
        return "is empty"
    kind = {list: "a list", str: "text", bool: "true or false",
            int: "a number", float: "a number"}.get(type(value), "not a table")
    return f"is {kind}"


def _refuse(where: str, value: object, want: str) -> None:
    raise ValueError(f"luria.yaml: {where} {_said(value)} — {want}")


def normalize(parsed: object, defaults: dict, families: tuple[str, ...]) -> dict:
    """`parsed` with each empty table made explicit, or a refusal naming the
    first thing in it that has the wrong shape."""
    if not isinstance(parsed, dict):
        _refuse("the file", parsed, "it is a table of settings, `key: value`")
    out = dict(parsed)
    tables = {k for k, v in defaults.items() if isinstance(v, dict)}
    for name in sorted({*tables, *families, *UNSHIPPED} & set(out), key=str):
        value = out[name]
        if value is None:
            out[name] = {}
        elif not isinstance(value, dict):
            _refuse(f"{name}:", value, f"`{name}:` is a table, so write each "
                                       f"entry as `name: …` under it")
    for family in TABLED:
        for name, entry in (out.get(family) or {}).items():
            _entry(family, name, entry)
    for name, entry in (out.get("fragments") or {}).items():
        if not isinstance(entry, (str, dict)):
            _refuse(f"fragments.{name}:", entry,
                    "name the file its entries are collected into")
    return out


def _entry(family: str, name: object, entry: object) -> None:
    where = f"{family}.{name}"
    required = REQUIRED.get(family, ())
    if entry is None and family == "vocabularies":
        return                                  # a vocabulary with no values
    if not isinstance(entry, dict):
        wants = (f"with at least {' and '.join(f'`{k}:`' for k in required)}"
                 if required else "of settings")
        _refuse(f"{where}:", entry, f"it is a table {wants}")
    for key in required:
        if key not in entry:
            what = ("the directory its entries are filed in" if key == "dir"
                    else "the directory its books are written to")
            raise ValueError(f"luria.yaml: {where}: has no `{key}:` — "
                             f"name {what}")
        if not isinstance(entry[key], str) or not entry[key].strip():
            _refuse(f"{where}.{key}:", entry[key] or None, "write a path")
    for key in ("fields", "references"):
        if entry.get(key) is not None and not isinstance(entry[key], dict):
            _refuse(f"{where}.{key}:", entry[key],
                    "it is a table, so write each field as `name: {…}` under it")
