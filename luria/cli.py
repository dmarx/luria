"""`luria` — one entry point for the whole record, driven by Fire (ADR-039).

    luria lint          check the record; the only command that can fail
    luria link [--fix]  rewrite bare references as hyperlinks
    luria repair        write every mechanical source repair: links, a
                        journal entry's missing `created:`; --prune_stale
                        also removes acknowledgements that excuse nothing
    luria ack           write an acknowledgement directive from the scan,
                        with a reason you supply; no code, no reason, and it
                        prints what could be acknowledged instead
    luria new [kind]    scaffold an entry: the journal by default, or any
                        configured scheme or fragment dir (adr, dp, changelog)
    luria relate        write a relation into an existing document's
                        frontmatter: SOURCE FIELD TARGET, or a drafts file
    luria concretize    assign real numbers to temporary codes (ADR-049);
                        --check is the trunk's guard
    luria unconcretize  give a document's number back: CODE... become
                        temporary codes, rewritten wherever they are cited
    luria migrate       execute a migration spec: rename a scheme, move
                        documents between schemes (ADR-040)
    luria remotes       other projects' records cited from this one
    luria export        write the record as a SQLite database, for querying
    luria facts         print the record as clingo facts, for the logic core
                        or for rules of your own
    luria init          scaffold the record into a project that has none
    luria config        write a starting luria.yaml and stop, for editing
                        before anything is scaffolded
    luria upgrade       carry a record across a version boundary; every
                        command under it is temporary and says what has to
                        be true before it is deleted
    luria mcp           serve luria's write operations to an agent over MCP
                        (stdio): `source_of` a generated line, `edit_source`

Two more exist for CI, which is their only regular caller:

    luria collect       assemble fragment directories into their views;
                        --version and --at make a release's section
    luria release-notes print a version's changelog section for its
                        release page

Each command is a plain typed function (`<module>.run`), and Fire derives the
flags and help from the signatures and docstrings — there is no argparse
layer left to drift from the functions it wrapped. A command signals failure
by raising `SystemExit`, never by returning a value: Fire prints return
values, and a CI gate's exit code is not output.

The modules still run standalone (`python -m luria.ref_status --all`) via the
same functions — useful when a project vendors one file instead of installing
the package.
"""

import sys

import fire

from . import (ack, collect, concretize, export, facts, init,
               link_refs, lint, mcp, migrate, new, relate, release_notes, remotes,
               repair, unconcretize, upgrade)

COMMANDS = {
    "lint": lint.run,
    "link": link_refs.run,
    "repair": repair.run,
    "ack": ack.run,
    "new": new.run,
    "relate": relate.run,
    "concretize": concretize.run,
    "unconcretize": unconcretize.run,
    "migrate": migrate.run,
    "remotes": remotes.run,
    "export": export.run,
    "facts": facts.run,
    "init": init.run,
    "config": init.config_run,
    "collect": collect.run,
    "release-notes": release_notes.run,
    "upgrade": upgrade.run,
    "mcp": mcp.run,
}

# Run by CI on every push; runnable by hand, but nothing in the contributor
# workflow needs them — `collect` even mildly misfires locally, consuming
# fragments a reviewer was meant to see on the branch.
CI_COMMANDS = {
    "collect": ("luria.collect", "assemble fragments into their views"),
    "release-notes": ("luria.release_notes",
                      "print a version's changelog section"),
}


# A command that is gone, and what to do instead. Fire's own answer to an
# unknown command names none of that, and a CI step that ran it would fail
# with nothing to go on (DP-001).
RETIRED = {
    "index": ("luria writes no view: mantle's publication (views.yaml) "
              "writes every page, and the fragment-link check `--verify` ran "
              "is part of `luria lint` (ADR-181). Delete the step, and "
              "`verify:` from any call to the generate action."),
}


def _survivable_console() -> None:
    """Never let a console encoding turn output into a traceback.

    Every file this package reads and writes is UTF-8 by construction, but the
    *console* belongs to the platform: a Windows terminal at cp1252 cannot
    encode the arrow in `luria init → path`, and the default behaviour is to
    raise rather than to degrade. That turned a scaffold into a stack trace on
    a machine where nothing was wrong (#112).

    The stream keeps its own encoding — writing UTF-8 at a cp1252 console
    would trade a crash for mojibake — and only its error handling changes, so
    a character the console cannot show becomes `?` and the line still reads.
    Set `PYTHONUTF8=1` for full fidelity."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError, OSError):
            pass          # not a reconfigurable stream; nothing to protect


def main() -> int:
    _survivable_console()
    from .timing import timed
    from .config import ConfigError
    if sys.argv[1:2] and sys.argv[1] in RETIRED:
        print(f"luria {sys.argv[1]}: retired. {RETIRED[sys.argv[1]]}",
              file=sys.stderr)
        return 2
    try:
        with timed("command " + " ".join(sys.argv[1:2] or ["(none)"])):
            fire.Fire(COMMANDS, name="luria")
    except ConfigError as why:
        # A refusal is an instruction: print it, not the stack above it.
        print(f"luria: {why}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
