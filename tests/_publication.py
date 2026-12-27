# tests/_publication.py
"""Bind a fixture's pages in its views.yaml, as `luria upgrade publication`
would: a scheme read as one page (`render: document`) is refused at load
until a binding writes it (ADR-180), so a fixture that declares one binds it,
with the same code the upgrade runs rather than a hand-written copy."""
from __future__ import annotations

from pathlib import Path

import yaml

from luria import rendering_keys


def bind_documents(root: Path) -> Path:
    """Write (or extend) `root/views.yaml` with a `scheme-document` binding
    for every scheme read as one page that none writes yet."""
    parsed = yaml.safe_load((root / "luria.yaml").read_text(encoding="utf-8")) or {}
    parsed = parsed.get("luria", parsed)
    views = root / "views.yaml"
    current = (yaml.safe_load(views.read_text(encoding="utf-8")) or {}) if views.exists() else {}
    files = current.setdefault("files", {}) or {}
    current["files"] = files
    for moved in rendering_keys.moves(parsed, rendering_keys.bound(root)):
        if moved.keep:
            files[moved.name] = moved.binding
    views.write_text(yaml.safe_dump(current, sort_keys=False), encoding="utf-8")
    return views
