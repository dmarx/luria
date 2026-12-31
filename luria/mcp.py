# luria/mcp.py
"""`luria mcp` — luria's write operations, served to an agent over the
Model Context Protocol (stdio).

    luria mcp                      # the record of the working directory
    LURIA_ROOT=path luria mcp      # another one
    python -m luria.mcp            # the same, without the console script

Register it with an agent's client, e.g. `claude mcp add luria -- luria
mcp`. Reads stay with mantle's record server, which answers from the
site's own search and queries (mantle's ADR-024); this server holds the
verbs that change the working tree, each a luria verb with one
implementation, served rather than re-written (ADR on serving writes
over MCP). The first slice:

- `source_of(path, line)`: which source a line of a generated file comes
  from — the binding, and the passage and its line (`luria.provenance`).
- `edit_source(path, old, new)`: replace text once in a record document
  or luria.yaml, refused in luria's words if luria would refuse the result
  (`luria.source_edit`).

Later slices serve `new`, `link --fix`, `repair` and `lint`/`explain` the
same way. Nothing here commits, pushes or opens a pull request.
"""

from __future__ import annotations

from .mcp_protocol import serve
from .provenance import source_of
from .source_edit import edit_source


def _text(what: str) -> dict:
    return {"type": "string", "description": what}


INSTRUCTIONS = (
    "Writes to this record's working tree with luria's own verbs. It never "
    "commits, pushes or opens a pull request: that is yours to do, on a "
    "branch. Before changing a line of a generated file (stamped GENERATED, "
    "such as CLAUDE.md), ask `source_of` which source holds it, and edit that "
    "with `edit_source`; mantle rewrites the generated file from it. Run "
    "`luria lint` after editing. To search or read the record, use mantle's "
    "record server.")


def tools() -> list[dict]:
    """The tools, each a luria verb."""
    return [
        {
            "name": "source_of",
            "description": (
                "Which source a line of a file comes from. For a file mantle "
                "generates: the views.yaml binding that writes it (from its "
                "stamp), and the passage — its code, file and line — whose "
                "text the line is; a heading is the passage's `title:`, and a "
                "line a query produced names the query. A composition (such as "
                "CLAUDE.md) is followed through its parts; other layouts are "
                "matched by text. A line it cannot place comes back "
                "`resolved: false` with the reason (a stale file, several "
                "candidates, a blank line). A file nothing generates is its "
                "own source."),
            "inputSchema": {"type": "object", "additionalProperties": False,
                            "required": ["path", "line"], "properties": {
                                "path": _text("The file, relative to the repository's root."),
                                "line": {"type": "integer", "minimum": 1,
                                         "description": "The line, counted from 1."}}},
            "run": lambda a: source_of(a["path"], a["line"]),
        },
        {
            "name": "edit_source",
            "description": (
                "Replace `old` with `new` in a record document (a passage, a "
                "decision, any scheme's file) or luria.yaml, in the working "
                "tree. `old` must occur exactly once. The result is checked by "
                "luria before it is written — the document's frontmatter, "
                "title and contract, or the configuration's load — and an "
                "edit luria refuses is refused with luria's message and not "
                "written. A generated file is refused: edit the source "
                "`source_of` names."),
            "inputSchema": {"type": "object", "additionalProperties": False,
                            "required": ["path", "old", "new"], "properties": {
                                "path": _text("The source file, relative to the repository's root."),
                                "old": _text("The exact text to replace; it must occur once."),
                                "new": _text("The text to put in its place.")}},
            "run": lambda a: edit_source(a["path"], a["old"], a["new"]),
        },
    ]


def run() -> None:
    """Serve luria's write operations over MCP on stdin and stdout, for an
    agent's client to start (`claude mcp add luria -- luria mcp`). Reads
    the record of the working directory, or LURIA_ROOT's."""
    import sys
    from .config import _own_version, current
    print(f"luria mcp: serving {current().root}", file=sys.stderr, flush=True)
    serve(tools(), info={"name": "luria", "version": _own_version()},
          instructions=INSTRUCTIONS)


if __name__ == "__main__":
    run()
