# luria/templating.py
"""The sandbox luria's own templates render in (`luria:NAME`).

Only the record description is a template now: every page over the
record is mantle's publication's (ADR-171). A strict undefined, so a
template naming a value its context lacks fails rather than printing
nothing, and the `cell` filter for a table cell.
"""
from __future__ import annotations

import functools
from pathlib import Path

import jinja2
from jinja2.sandbox import SandboxedEnvironment

PACKAGE_TEMPLATES = Path(__file__).parent / "view_templates"


@functools.lru_cache(maxsize=None)
def shipped(name: str) -> jinja2.Template:
    """One of luria's own templates (`luria:NAME`), compiled once per
    process: the package does not change under a running one."""
    from .adr_index import escape_cell
    env = SandboxedEnvironment(
        loader=jinja2.PrefixLoader(
            {"luria": jinja2.FileSystemLoader(str(PACKAGE_TEMPLATES))},
            delimiter=":"),
        undefined=jinja2.StrictUndefined,
        autoescape=False,
        keep_trailing_newline=True,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.filters["cell"] = escape_cell
    return env.get_template(name)
