# luria/promote_shared.py
"""`promote_vocabulary` over a field declared once, under `fields:` (#423).

A field taken with `use:` lives in the registry, not on a scheme, so a
planner reading only each scheme's own `fields:` never saw it: the
vocabulary was removed and every entry using the field was left holding
values nothing declared. Promoted, a shared field becomes a registered
relation, declared once as it was, and each scheme's narrowing rides along
as a narrowing of the relation (`promote.py` has the rest).
"""

from __future__ import annotations

from . import yaml_edit

# What a vocabulary field may say that a reference can say too. `closed` is
# dropped on purpose: a reference is closed by construction, which is the
# promotion's point.
CARRIED = {"vocabulary", "many", "required", "required_when",
           "forbidden_when", "label", "blurb", "closed"}


def _uses(spec) -> list[str]:
    """The shared fields a scheme takes with `use:`."""
    used = (spec.get("use") or []) if isinstance(spec, dict) else []
    return [used] if isinstance(used, str) else list(used)


def plan_shared(raw: dict, name: str, where: str,
                keep: bool = False) -> tuple[tuple[str, tuple[str, ...]], ...]:
    """Each field under the top-level `fields:` drawing from `name`, with
    the schemes taking it. One becomes a registered relation, so what a
    relation cannot say — on the shared definition, or as a scheme's
    redefinition rather than a narrowing — is refused, not dropped (DP-1).
    Keeping the values, the field stays a field, so nothing is refused but
    a status field."""
    from .registry import _NARROWING
    out = []
    for field, fspec in (raw.get("fields") or {}).items():
        if not isinstance(fspec, dict) or fspec.get("vocabulary") != name:
            continue
        if field == "status":
            raise SystemExit(f"{where}: fields.status draws from it, and "
                             f"standing is read off a status vocabulary's "
                             f"words — they are not documents")
        extra = sorted(set(fspec) - CARRIED)
        if extra and not keep:
            raise SystemExit(
                f"{where}: fields.{field} declares "
                f"{', '.join(chr(96) + k + chr(96) for k in extra)}, which a "
                f"reference cannot carry — remove it first, so the record "
                f"does not silently check less")
        if not keep and field in (raw.get("relations") or {}):
            raise SystemExit(
                f"{where}: fields.{field} would become relations.{field}, "
                f"which is already declared — rename one first")
        users = []
        for prefix, spec in (raw.get("schemes") or {}).items():
            if field not in _uses(spec):
                continue
            local = ((spec.get("fields") or {}).get(field)) or {}
            for key, value in local.items():
                if keep:
                    break
                if key not in _NARROWING and value != fspec.get(key):
                    raise SystemExit(
                        f"{where}: {prefix}.{field} sets `{key}` where "
                        f"fields.{field} says otherwise; a relation is "
                        f"narrowed per scheme "
                        f"({', '.join(sorted(_NARROWING))}), not redefined "
                        f"— make the scheme's field its own, or drop `{key}`")
            users.append(str(prefix))
        out.append((str(field), tuple(sorted(users))))
    return tuple(out)


def edit_shared(data, p) -> None:
    """Each shared field becomes `relations.<field>`, declared once as it
    was. A condition (`required_when`, `forbidden_when`) is not a relation's
    to hold, so it moves onto each scheme as a narrowing; a scheme's own
    narrowing rides along, and its restatements of the definition go."""
    from .registry import _NARROWING
    for field, users in p.shared:
        old = data["fields"][field]
        relation = {"field": field,
                    "between": {scheme: p.prefix for scheme in users},
                    "many": bool(old.get("many", False)),
                    "required": bool(old.get("required", False)),
                    "group": True}
        for key in ("label", "blurb"):
            if key in old:
                relation[key] = old[key]
        conditions = {k: old[k] for k in ("required_when", "forbidden_when")
                      if k in old}
        yaml_edit.ensure(data, ("relations",))[field] = relation
        del data["fields"][field]
        if not data["fields"]:
            del data["fields"]
        for scheme in users:
            spec = data["schemes"][scheme]
            used = spec["use"]
            if isinstance(used, str):
                del spec["use"]
            else:
                used.remove(field)
                if not used:
                    del spec["use"]
            own = spec.get("fields") or {}
            local = own.pop(field, None) or {}
            if "fields" in spec and not spec["fields"]:
                del spec["fields"]
            narrowing = {**conditions, **{k: v for k, v in local.items()
                                           if k in _NARROWING}}
            if narrowing:
                yaml_edit.ensure(spec, ("references",))[field] = narrowing
