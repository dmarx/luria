# luria/view_checks.py
"""What only the rendered views can show: `luria index --verify`.

Rendering and linting are independent (ADR-tmpuc5lo). The lint reads
sources and renders nothing; this renders every view and report in memory,
writes nothing, and reports what the rendering found:

- violations (exit 1): a template that does not render, a hand-written file
  in a view directory, and a fragment link that reaches nothing;
- the `RENDER_CLASSES` (`lint.RENDER_CLASSES`), status warnings under the
  same `fail_on`, `mute` and `baseline` dials as the lint's: a template
  transcluding a retired document, and a pinned view that drifted.

On a branch the generate action runs it with no view written; on the
default branch it runs after the views are.
"""
from __future__ import annotations

import sys
from pathlib import Path

from . import adr_index, anchors
from .config import current


def run() -> None:
    """Render every view in memory and report what the rendering found;
    exits 1 with one line per violation."""
    from . import lint
    from .read_pass import one_pass
    errors: list[str] = []
    with one_pass():
        rendered = adr_index.outputs(skip_broken_views=True)
        check_views(errors, rendered)
        check_view_dirs(errors, rendered)
        check_anchors(errors, rendered)
        lint.enforce(errors, render_sections(rendered),
                     set(lint.RENDER_CLASSES))
    if errors:
        print(f"luria: {len(errors)} violation(s) in the rendered views",
              file=sys.stderr)
        for e in errors:
            print(f"  {e}", file=sys.stderr)
        raise SystemExit(1)
    print(f"luria index: {len(rendered)} file(s) render clean")


def render_sections(rendered: dict[Path, str] | None = None
                    ) -> list[tuple[str, str, list[str]]]:
    """The status classes the rendering finds, as (class, headline, rows)."""
    sections: list[tuple[str, str, list[str]]] = []
    # A view carrying a retired document's text into its output
    # (ADR-130). The citation scan cannot see it: the output is
    # generated, so it is excluded and nobody could annotate it there. The
    # render knows which template line read what, so the site is that line.
    from . import view_reads
    transcluded = view_reads.retired_rows(rendered)
    if transcluded:
        sections.append((
            "retired-transclusions",
            f"{len(transcluded)} template site(s) transclude a retired "
            "document into a view (`inactive-ok:` in a template comment at "
            "the site acknowledges it)", transcluded))

    # A pinned view whose pin no longer holds (ADR-130): the record
    # moved under a published output, or the output was edited by hand.
    from . import view_pins
    drifted = view_pins.drift_rows()
    if drifted:
        sections.append((
            "view-drift",
            f"{len(drifted)} pinned view(s) no longer match what was "
            "endorsed", drifted))

    return sections


def check_views(errors: list[str],
                rendered: dict[Path, str] | None = None) -> None:
    """A template that does not render (ADR-130). Views are rendered
    on the default branch only, so without this a typo in a code, a field
    or a template's syntax would merge clean and fail the job after it."""
    from . import views
    errors.extend(views.errors(rendered))


def check_view_dirs(errors: list[str],
                    rendered: dict[Path, str] | None = None) -> None:
    """A view directory holds only generated files (ADR-021), so a
    hand-written file inside one is a violation — computed against what the
    generator would write, in memory, so the check reads sources and writes
    nothing.

    Staleness — a committed view that differs from the generator's output —
    is not checked here. It is a property of the default branch, where the
    views are committed, and `luria index --check` in the generation job
    answers it there (ADR-068); a branch carries the default branch's copies
    and has nothing to be stale against. For the same reason a file in a view
    directory that says it was generated is left alone: it is a view the
    generator no longer writes, which `luria index` deletes and `--check`
    reports, not something a person wrote."""
    cfg = current()
    for path in adr_index.staleness(rendered).orphaned:
        if "luria index" in path.read_text(encoding="utf-8"):
            continue
        errors.append(f"{cfg.rel(path)}: not something the generator wrote — "
                      "a view directory holds only generated files (ADR-021); "
                      "file the content as a source")


def check_anchors(errors: list[str],
                  rendered: dict[Path, str] | None = None) -> None:
    """A fragment link that does not reach what it names.

    Two shapes. `<a name=>` alone is addressable in the repository and on
    GitHub, where a fragment is a real navigation, and not on the site the
    record publishes to, whose router scrolls with `getElementById` — so the
    link works everywhere a contributor checks and fails where readers use
    it (ADR-099). Nothing at all is the plainer case, and it became
    checkable only once luria owned a slugger of its own: a heading's anchor
    is the publisher's, and a check that guessed at it would report links
    that work (ADR-100).

    Read against the RENDER, not the committed tree — see
    `anchors.documents`."""
    cfg = current()
    for f in anchors.scan(anchors.documents(rendered), cfg.is_generated,
                              cfg.link_base):
        where = (f"{cfg.rel(f.source)}:{f.line}: `#{f.fragment}` "
                 f"in {cfg.rel(f.target)}")
        if f.kind == "name-only":
            # A view's anchor is the generator's, so the remedy is a code
            # change and not an edit to the page the next build would erase.
            fix = ("the generator writes it that way"
                   if f.generated else "run `luria link --fix`")
            errors.append(f"{where} is reachable by `<a name=>` only, which a "
                          f"published site cannot scroll to — {fix}")
        else:
            errors.append(f"{where} reaches no heading and no `id` — a "
                          f"reworded heading, a typo, or a link written "
                          f"against a page that has moved on")
