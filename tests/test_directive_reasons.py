# tests/test_directive_reasons.py
"""A directive's reason is not a citation (ADR-167).

The scan has always hidden a directive's name and arguments: naming a code
in an acknowledgement is governing it, not citing it, or the annotation would
excuse itself (DP-013). The reason after the dash was read as prose, and on
nucleation that went wrong in both directions. `— Superseded by CLAIM-220`
cited CLAIM-220, a `Proposed` claim, so an acknowledgement's justification
was itself reported as a retired citation: 67 findings. And under a check
with a successor exception, the successor named in a reason satisfied the
exception, so 122 acknowledgements were reported as excusing nothing when
deleting them would have brought the match back.

So the scan hides the whole directive, reason included: exactly the comment
the directive parser reads, no more. A directive shown in prose, outside a
comment, hides only its head, so the rest of the sentence still cites.
"""
# unresolved-ok-file: ADR-777, ADR-778 — fixture codes naming no document
from __future__ import annotations

from pathlib import Path

from _scheme import decision

from luria import ref_status


def cited(project: Path, name: str, body: str) -> set[str]:
    path = project / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body)
    ref_status.forget_scan()
    docs = ref_status.load_docs()
    result = ref_status.scan([path], docs)
    return set(result.cited) | set(result.dangling)


def test_a_code_in_a_reason_is_not_cited(project):
    decision(project, 1, "Superseded")
    decision(project, 2, "Proposed")
    assert cited(project, "notes.md",
                 "<!-- pattern-ok: retired-citations ADR-001 — superseded by "
                 "ADR-002 -->\nSee ADR-001.\n") == {"ADR-001"}


def test_every_acknowledgement_hides_its_reason(project):
    """`unresolved-ok`'s reason naming a code that resolves to nothing would
    otherwise report that code as dangling."""
    decision(project, 1, "Active")
    assert cited(project, "notes.md",
                 "<!-- unresolved-ok: ADR-777 — like ADR-778, illustrative -->"
                 "\nSee ADR-777 and ADR-001.\n") == {"ADR-777", "ADR-001"}


def test_a_reason_over_several_lines_is_hidden_whole(project):
    decision(project, 1, "Superseded")
    decision(project, 2, "Active")
    decision(project, 3, "Active")
    assert cited(project, "notes.md",
                 "<!-- pattern-ok-file: retired-citations ADR-001 — history;\n"
                 "     ADR-002 replaced it -->\nSee ADR-001. And ADR-003.\n"
                 ) == {"ADR-001", "ADR-003"}


def test_a_line_comment_hides_its_reason_and_not_the_next_line(project):
    decision(project, 1, "Superseded")
    decision(project, 2, "Active")
    decision(project, 3, "Active")
    assert cited(project, "src/m.py",
                 "# pattern-ok: retired-citations ADR-001 — ADR-002 is newer\n"
                 "x = 1  # per ADR-003\n") == {"ADR-003"}


def test_a_directive_shown_in_prose_hides_only_its_head(project):
    """An example in a sentence or a table row is not in a comment, and the
    words after its dash are the page's own: they still cite."""
    decision(project, 1, "Active")
    decision(project, 2, "Active")
    assert cited(project, "notes.md",
                 "| `pattern-ok: retired-citations ADR-001` — see ADR-002 |\n"
                 ) == {"ADR-002"}


def test_a_markdown_heading_is_not_a_comment(project):
    """`#` opens a comment in code and a heading in markdown."""
    decision(project, 1, "Active")
    decision(project, 2, "Active")
    assert cited(project, "notes.md",
                 "# Using pattern-ok: retired-citations ADR-001 — and ADR-002\n"
                 ) == {"ADR-002"}
