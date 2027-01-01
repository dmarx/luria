# luria/registry_migrate.py
"""`luria upgrade relation-registry`: rewrite a per-scheme config to use
`relations:` and `fields:` (#423).

The rewrite groups what is already there: a relation declared alike on
several schemes, with its converse on their targets, becomes one entry
under `relations:`; a field table repeated word for word becomes one
under `fields:`, taken with `use:`. What a scheme said differently stays
on that scheme as a narrowing. Declarations of one field that differ in
what the relation is (its converse, direction, cardinality, whether it
is required) are registered apart and reported, since a difference
nobody chose is usually a copy that was not updated.

Nothing is written unless the rewritten config loads to the declarations
the original did, scheme by scheme (`signature`). The check runs on the
text about to be written, so it covers the rewrite, not a plan of it."""
from __future__ import annotations

import copy
import dataclasses
from collections import Counter
from pathlib import Path

import yaml

from . import comment_rehome, config, writes, yaml_edit
from .config import CONFIG_NAME

# What a declaration says the relation is. Two declarations of one field
# that agree on these are one relation. `required` is not among them: a
# relation can be demanded on one scheme and optional on another, which a
# scheme says by narrowing; label and blurb are words, kept the same way.
_MEANING = ("converse", "derived", "many", "explain", "invariant")
_DEFAULTS = {"converse": "", "derived": False, "many": False,
             "required": True, "explain": "", "invariant": ""}
# Kept on the scheme when the registry carries the rest.
_LOCAL = ("required_when", "forbidden_when")


def signature(cfg) -> dict:
    """Every scheme's declarations, normalized so two configs that mean the
    same thing compare equal however they were written."""
    out = {}
    for prefix, scheme in cfg.schemes.items():
        refs = {r.field: dataclasses.replace(r, scheme=tuple(sorted(r.scheme)))
                for r in scheme.references}
        vocabs = {v.field: v for v in scheme.vocabularies}
        plain = {p.field: p for p in scheme.plain_fields}
        out[prefix] = (refs, vocabs, plain, tuple(sorted(scheme.requires)))
    return out


def _eff(decl: dict, key: str):
    value = decl.get(key, _DEFAULTS[key])
    return _DEFAULTS[key] if value is None else value


def _targets(decl: dict) -> list[str]:
    s = decl.get("scheme")
    return sorted([s] if isinstance(s, str) else list(s or ()))


def plan(raw: dict) -> tuple[dict, dict, list[str]]:
    """(relations, fields, notes) for the per-scheme config `raw`."""
    schemes = raw.get("schemes") or {}
    refs = {(s, f): d for s, spec in schemes.items()
            for f, d in ((spec or {}).get("references") or {}).items()}

    def primary(s: str, f: str, d: dict) -> bool:
        if _eff(d, "derived"):
            return False
        c = _eff(d, "converse")
        if not c or c == f:
            return True
        partners = [refs.get((t, c)) for t in _targets(d)]
        if any(p and _eff(p, "derived") for p in partners):
            return True
        return f < c            # an undirected pair: either side, once

    groups: dict[tuple, list[str]] = {}
    for (s, f), d in refs.items():
        if primary(s, f, d):
            key = (f, tuple(_eff(d, k) for k in _MEANING))
            groups.setdefault(key, []).append(s)

    notes: list[str] = []
    by_field = Counter(f for f, _ in groups)
    for f in sorted(n for n, c in by_field.items() if c > 1):
        said = "; ".join(
            f"{', '.join(sorted(ss))}: " + ", ".join(
                f"{k} {v}" for k, v in zip(_MEANING, m) if v != _DEFAULTS[k])
            for (ff, m), ss in sorted(groups.items()) if ff == f)
        notes.append(f"`{f}` declarations differ, so they are registered "
                     f"apart — {said}")

    relations: dict[str, dict] = {}
    taken: Counter = Counter()
    for (f, meaning), sources in sorted(groups.items()):
        m = dict(zip(_MEANING, meaning))
        between = {s: _targets(refs[(s, f)]) for s in sorted(sources)}
        c = m["converse"]
        partners: dict[str, dict] = {}
        derived = None
        if c and c != f:
            sources_of: dict[str, set] = {}
            for s, ts in between.items():
                for t in ts:
                    if t in schemes:      # a remote target takes no converse
                        sources_of.setdefault(t, set()).add(s)
            ok = True
            for t, ss in sources_of.items():
                p = refs.get((t, c))
                if (p is None or set(_targets(p)) != ss
                        or _eff(p, "converse") != f
                        or not _eff(p, "many") or _eff(p, "required")
                        or _eff(p, "explain") or _eff(p, "invariant")
                        or any(k in p for k in _LOCAL)):
                    ok = False
                    break
                partners[t] = p
            flags = {bool(_eff(p, "derived")) for p in partners.values()}
            if not ok or len(flags) > 1:
                notes.append(f"`{f}` on {', '.join(sorted(sources))}: its "
                             f"converse `{c}` is not declared alike on every "
                             f"target, so it stays per scheme")
                continue
            derived = "converse" if flags == {True} else None
        if c == f:
            lopsided = [s for s, ts in between.items()
                        if set(ts) != set(ts) | {x for x, xs in between.items()
                                                 if s in xs}]
            if lopsided:
                notes.append(f"`{f}` on {', '.join(lopsided)} does not name "
                             f"every scheme that names it, so it stays per "
                             f"scheme")
                continue
        decls = [refs[(s, f)] for s in sources]
        if len(decls) + len(partners) < 2:
            continue
        name = f if not taken[f] else f"{f}-{taken[f] + 1}"
        taken[f] += 1
        entry: dict = {"field": f}
        if c:
            entry["converse"] = c
        if derived:
            entry["derived"] = derived
        for k in ("many", "explain", "invariant"):
            if m[k] != _DEFAULTS[k]:
                entry[k] = m[k]
        required = Counter(bool(_eff(d, "required")) for d in decls)
        if required.most_common(1)[0][0] is not True:
            entry["required"] = False
        for k in ("label", "blurb"):
            words = {d.get(k) for d in decls}
            if len(words) == 1 and None not in words:
                entry[k] = words.pop()
        for k, mine in (("label", "converse_label"),
                        ("blurb", "converse_blurb")):
            words = {p.get(k) for p in partners.values()}
            if partners and len(words) == 1 and None not in words:
                entry[mine] = words.pop()
        entry["between"] = {s: (ts[0] if len(ts) == 1 else ts)
                            for s, ts in between.items()}
        relations[name] = entry

    fields = _shared_fields(schemes)
    return relations, fields, notes


def _shared_fields(schemes: dict) -> dict:
    """A field table repeated word for word on two or more schemes; the
    commonest version where a field has several."""
    seen: dict[str, Counter] = {}
    for spec in schemes.values():
        for name, table in ((spec or {}).get("fields") or {}).items():
            seen.setdefault(name, Counter())[yaml.safe_dump(
                table, sort_keys=True)] += 1
    out = {}
    for name, counts in sorted(seen.items()):
        text, n = counts.most_common(1)[0]
        if n >= 2:
            out[name] = yaml.safe_load(text)
    return out


def _rewrite(text: str, relations: dict, fields: dict) -> str:
    doc = yaml_edit.load(text)
    root = doc.get("luria", doc)
    schemes = root["schemes"]
    for entry in relations.values():
        f, c = entry["field"], entry.get("converse")
        targets: set[str] = set()
        for s, ts in entry["between"].items():
            _narrow(schemes[s], f, entry, forward=True)
            targets |= {ts} if isinstance(ts, str) else set(ts)
        if c and c != f:
            for t in sorted(targets & set(schemes)):
                _narrow(schemes[t], c, entry, forward=False)
    for name, table in fields.items():
        for spec in schemes.values():
            local = spec.get("fields") or {}
            if name in local and _plain(local[name]) == table:
                del local[name]
                if not local:
                    del spec["fields"]
                used = spec.get("use")
                if used is None:
                    spec.insert(_position(spec), "use", [name])
                else:
                    used.append(name)
    at = list(root.keys()).index("schemes")
    if fields:
        root.insert(at, "fields", copy.deepcopy(fields))
    if relations:
        root.insert(at, "relations", copy.deepcopy(relations))
    return yaml_edit.dump(doc)


def _plain(node):
    return yaml.safe_load(yaml_edit.dump(node)) if node is not None else None


def _position(spec) -> int:
    keys = list(spec.keys())
    for k in ("fields", "references"):
        if k in keys:
            return keys.index(k)
    return len(keys)


def _narrow(spec, field: str, entry: dict, forward: bool) -> None:
    """Leave on the scheme only what the registry does not say."""
    refs = spec["references"]
    decl = refs[field]
    keep = set(_LOCAL) if forward else set()
    if forward:
        mine = bool(_eff(decl, "required"))
        if mine != entry.get("required", True):
            decl["required"] = mine
            keep.add("required")
    for k in ("label", "blurb"):
        said = entry.get(k if forward else f"converse_{k}")
        if k in decl and decl[k] != said:
            keep.add(k)
    for k in list(decl.keys()):
        if k not in keep:
            del decl[k]
    if not decl:
        del refs[field]
    if not refs:
        del spec["references"]


def _placer(relations: dict, fields: dict):
    """Where a declaration the registry replaced went: a scheme's field
    to `fields.<name>`, a scheme's reference (either direction) to
    `relations.<name>`. `comment_rehome` reads it to carry each comment
    above the key it explained."""
    owner = {}
    for name, entry in relations.items():
        owner[entry["field"]] = name
        if entry.get("converse"):
            owner.setdefault(entry["converse"], name)

    def place(path: tuple[str, ...]) -> tuple[str, ...] | None:
        if path[:1] == ("luria",):
            moved = place(path[1:])
            return ("luria", *moved) if moved else None
        if len(path) < 4 or path[0] != "schemes":
            return None
        kind, name, rest = path[2], path[3], path[4:]
        if kind == "fields" and name in fields:
            return ("fields", name, *rest)
        if kind == "references" and name in owner:
            return ("relations", owner[name], *rest)
        return None
    return place


def _lost_comments(old: str, new: str) -> list[str]:
    """Comments of `old`, whole-line or trailing, whose words `new` no
    longer has anywhere, in order. A comment copied across schemes is
    written once above the shared declaration, and that is not a loss."""
    def notes(text: str) -> list[str]:
        out = []
        for line in text.splitlines():
            s = line.strip()
            if s.startswith("#"):
                out.append(s)
            elif comment_rehome._inline(line):
                out.append(comment_rehome._inline(line))
        return out
    kept = set(notes(new))
    return list(dict.fromkeys(s for s in notes(old) if s not in kept))


def run(root: Path, dry_run: bool = False) -> None:
    path = root / CONFIG_NAME
    text = path.read_text(encoding="utf-8")
    raw = yaml.safe_load(text) or {}
    raw = raw.get("luria", raw)
    if raw.get("relations") or raw.get("fields"):
        print("relation-registry: this config already declares `relations:` "
              "or `fields:`; nothing to do")
        return
    relations, fields, notes = plan(raw)
    for note in notes:
        print(f"  {note}")
    if not relations and not fields:
        print("relation-registry: nothing is declared twice; nothing to do")
        return
    new, _ = comment_rehome.rehome(
        text, _rewrite(text, relations, fields), _placer(relations, fields))
    before = signature(config.load(root, text=text))
    after = signature(config.load(root, text=new))
    if before != after:
        changed = sorted(p for p in before.keys() | after.keys()
                         if before.get(p) != after.get(p))
        raise SystemExit(
            "luria upgrade relation-registry: the rewrite would change what "
            f"{', '.join(changed)} declare(s), so nothing was written. This "
            "is a bug in the upgrade; the config is unchanged.")
    lost = _lost_comments(text, new)
    if lost:
        print(f"  {len(lost)} comment(s) sat on declarations the registry "
              f"replaced; put back any still worth keeping:")
        for line in lost:
            print(f"    {line}")
    print(f"  {len(relations)} relation(s) and {len(fields)} field(s) "
          f"registered: " + ", ".join(sorted(relations) + sorted(fields)))
    if dry_run:
        print(f"  would write {CONFIG_NAME} "
              f"({len(text.splitlines())} lines to {len(new.splitlines())})")
        return
    writes.write_text(path, new)
    print(f"  wrote {CONFIG_NAME} ({len(text.splitlines())} lines to "
          f"{len(new.splitlines())})")
