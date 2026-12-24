# luria/registry.py
"""The relation registry and reusable field definitions (#423).

A relation used by many schemes was declared on each of them, both ends,
and nothing kept the copies in step: a converse named on five schemes and
forgotten on eleven was valid on every one. `relations:` declares a
relation once, with both ends; `fields:` declares a field once, for any
scheme to take with `use:`. Both are expanded here into the per-scheme
tables the rest of luria reads, so nothing downstream changes, and a
config written per scheme still loads as it always did.

A scheme may still declare a registered field itself, to narrow it: make
it required there, say when, or label it for that scheme. Restating what
the registry says is accepted; saying something else is refused, because
then the relation would not be one relation (DP-003)."""
from __future__ import annotations

import copy
import dataclasses

from . import config

# What a relation entry may say. The forward side's keys are a reference's;
# the converse side's label and blurb are its own, everything else about
# it follows from the forward side.
_RELATION_KEYS = {f.name for f in
                  dataclasses.fields(config.RegisteredRelation)}
# What a scheme's own declaration of a registered field may set: narrowings,
# and the words a page shows.
_NARROWING = {"required", "required_when", "forbidden_when", "label", "blurb"}


def expand(raw: dict) -> dict:
    """`raw` with `relations:` and `fields:` expanded into its schemes.

    Returns a new mapping; the registry tables are kept as declared, for
    the settings and docs that describe them."""
    relations = raw.get("relations") or {}
    shared = raw.get("fields") or {}
    if not relations and not shared and not any(
            isinstance(s, dict) and "use" in s
            for s in (raw.get("schemes") or {}).values()):
        return raw
    out = dict(raw)
    schemes = copy.deepcopy(raw.get("schemes") or {})
    out["schemes"] = schemes
    _fields(schemes, shared)
    _relations(schemes, relations,
               {str(r).upper() for r in (raw.get("remotes") or {})})
    return out


def _fields(schemes: dict, shared: dict) -> None:
    for prefix, spec in schemes.items():
        if not isinstance(spec, dict) or "use" not in spec:
            continue
        used = spec.pop("use") or []
        if isinstance(used, str):
            used = [used]
        local = spec.setdefault("fields", {}) or {}
        spec["fields"] = local
        for name in used:
            if name not in shared:
                raise ValueError(
                    f"luria.yaml: schemes.{prefix}.use: `{name}` is not a "
                    f"field declared under the top-level `fields:` "
                    f"(declared: {', '.join(sorted(shared)) or 'none'})")
            merged = copy.deepcopy(shared[name])
            merged.update(local.get(name) or {})
            local[name] = merged


def _relations(schemes: dict, relations: dict,
               remotes: set[str] = frozenset()) -> None:
    """Each relation's declarations, put on its schemes. A target in a
    remote's namespace is named as a target and given no converse: the
    other record's documents are not this one's to write into (ADR-016)."""
    generated: dict[tuple[str, str], dict] = {}
    origin: dict[tuple[str, str], str] = {}

    def put(prefix: str, field: str, decl: dict, name: str) -> None:
        key = (prefix, field)
        if key in generated:
            held = generated[key]
            if origin[key] != name or held.get("converse") != decl.get(
                    "converse") or held.get("derived") != decl.get("derived"):
                raise ValueError(
                    f"luria.yaml: relations.{name}: `{field}` on {prefix} is "
                    f"already declared by relations.{origin[key]}; one field "
                    f"is one relation")
            held["scheme"] = sorted(set(held["scheme"]) | set(decl["scheme"]))
            return
        generated[key] = decl
        origin[key] = name

    for name, spec in relations.items():
        where = f"luria.yaml: relations.{name}"
        if not isinstance(spec, dict):
            raise ValueError(f"{where}: a relation is a mapping")
        unknown = set(spec) - _RELATION_KEYS
        if unknown:
            raise ValueError(f"{where}: unknown key(s) {sorted(unknown)}; a "
                             f"relation takes {sorted(_RELATION_KEYS)}")
        field = spec.get("field")
        if not field:
            raise ValueError(f"{where}: `field` names the field the relation "
                             "is stored in")
        converse = spec.get("converse") or ""
        derived = spec.get("derived")
        if derived not in (None, "converse", "field"):
            raise ValueError(f"{where}: `derived` is `converse`, `field` or "
                             f"absent, not {derived!r}")
        if derived and not converse:
            raise ValueError(f"{where}: `derived: {derived}` needs a "
                             "`converse` to be computed from")
        complete = spec.get("complete", False)
        if not isinstance(complete, bool):
            raise ValueError(f"{where}.complete must be true or false, not "
                             f"{complete!r}")
        if complete and derived:
            raise ValueError(f"{where}: `complete` writes both sides, and "
                             f"`derived: {derived}` names a side that is never "
                             "written — a directed pair cannot be complete "
                             "(ADR-174)")
        if complete and not converse:
            raise ValueError(f"{where}: `complete` needs a `converse` to "
                             "write")
        if derived and converse == field:
            raise ValueError(f"{where}: a self-converse relation is both of "
                             "its own sides, so neither is derived")
        between = spec.get("between")
        if not isinstance(between, dict) or not between:
            raise ValueError(f"{where}: `between` maps each source scheme to "
                             "the scheme(s) it points at")
        sources_of: dict[str, set[str]] = {}
        for source, targets in between.items():
            targets = [targets] if isinstance(targets, str) else list(targets)
            for prefix in [source, *targets]:
                if prefix not in schemes and (prefix == source
                                              or prefix not in remotes):
                    raise ValueError(f"{where}.between: `{prefix}` is not a "
                                     "scheme this config declares")
            forward = {"scheme": sorted(set(targets)),
                       "many": spec.get("many", False),
                       "required": spec.get("required", True)}
            for key in ("label", "blurb", "explain", "invariant",
                        "group", "complete"):
                if spec.get(key):
                    forward[key] = spec[key]
            if converse:
                forward["converse"] = converse
            if derived == "field":
                forward["derived"] = True
            put(source, field, forward, name)
            for target in targets:
                if target in schemes:
                    sources_of.setdefault(target, set()).add(source)
        if not converse or converse == field:
            if converse == field:
                for target, sources in sources_of.items():
                    put(target, field, {**{k: v for k, v in forward.items()
                                           if k != "scheme"},
                                        "scheme": sorted(sources)}, name)
            continue
        for target, sources in sources_of.items():
            back = {"scheme": sorted(sources), "converse": field,
                    "many": True, "required": False}
            if derived == "converse":
                back["derived"] = True
            if complete:
                back["complete"] = True
            for key, theirs in (("converse_label", "label"),
                                ("converse_blurb", "blurb")):
                if spec.get(key):
                    back[theirs] = spec[key]
            put(target, converse, back, name)

    for (prefix, field), decl in generated.items():
        refs = schemes[prefix].setdefault("references", {}) or {}
        schemes[prefix]["references"] = refs
        local = refs.get(field) or {}
        for key, value in local.items():
            if key in _NARROWING:
                continue
            said = decl.get(key)
            if key == "scheme":
                value = sorted({value} if isinstance(value, str)
                               else set(value))
            elif key in ("derived", "many", "complete") and said is None:
                said = False
            if value != said:
                raise ValueError(
                    f"luria.yaml: schemes.{prefix}.references.{field}.{key}: "
                    f"{value!r}, where the registered relation "
                    f"relations.{origin[(prefix, field)]} says {said!r}. A "
                    f"scheme may narrow a registered field "
                    f"({', '.join(sorted(_NARROWING))}), not redefine it")
        refs[field] = {**decl, **{k: v for k, v in local.items()
                                  if k in _NARROWING}}
