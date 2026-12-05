# tests/test_integer_fields.py
"""A plain field typed as a whole number, with a default and a range.

A vocabulary can carry a default, but its values are names, so a field a
project wants to sort on — a lead's rank from 0 to 100 — had no type that
says "a number" and no default to read when it is absent. Ordering then
happens in a template that has to guess what an unwritten value means, and
a typo such as `rank: 2O` passes the lint.

`type: integer` says the field holds a whole number; `min` and `max` bound
it; `default` is what an absent field is read as, by the checks, the record
page and the views alike, without the source being touched (ADR-076).
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from _config import merged

from luria import adr_index, config, contract, views


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


RANK = """
schemes:
  LEAD:
    dir: record/leads.d
    output: docs/leads
    fields:
      rank:
        type: integer
        min: 0
        max: 100
        default: 50
"""


def project(tmp_path, monkeypatch, extra: str = RANK) -> Path:
    write(tmp_path, "luria.yaml", merged(
        "issue_url: https://example.test/issues/{n}\n", extra))
    monkeypatch.setenv("LURIA_ROOT", str(tmp_path))
    config.reset()
    return tmp_path


def lead_contract():
    return contract.for_scheme(config.current().schemes["LEAD"])


def check(**frontmatter) -> list[str]:
    meta = {"status": "Open", "title": "A lead", "tags": ["record"],
            **frontmatter}
    return contract.violations(lead_contract(),
                               "record/leads.d/LEAD-001.md", meta, {})


# --- the document check -----------------------------------------------------

def test_a_number_in_range_is_clean(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    assert check(rank=10) == []


def test_the_bounds_are_inclusive(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    assert check(rank=0) == []
    assert check(rank=100) == []


def test_an_absent_field_with_a_default_is_clean(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    assert check() == []


def test_a_value_that_is_not_a_number_is_a_finding(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    errors = check(rank="high")
    assert len(errors) == 1, errors
    assert "`rank: high`" in errors[0]
    assert "whole number" in errors[0]


def test_a_fraction_is_a_finding(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    assert len(check(rank=12.5)) == 1


def test_a_boolean_is_not_a_number(tmp_path, monkeypatch):
    # YAML reads `yes` as True, and Python counts True as 1.
    project(tmp_path, monkeypatch)
    assert len(check(rank=True)) == 1


def test_a_value_out_of_range_is_a_finding(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    errors = check(rank=150)
    assert len(errors) == 1, errors
    assert "150" in errors[0] and "0" in errors[0] and "100" in errors[0]
    assert len(check(rank=-1)) == 1


def test_a_list_on_a_scalar_field_is_a_finding(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    assert len(check(rank=[10, 20])) == 1


def test_a_required_integer_must_be_written(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch, """
schemes:
  LEAD:
    dir: record/leads.d
    fields:
      rank:
        type: integer
        required: true
""")
    errors = check()
    assert len(errors) == 1 and "no `rank:`" in errors[0], errors
    assert check(rank=7) == []


def test_without_bounds_any_whole_number_passes(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch, """
schemes:
  LEAD:
    dir: record/leads.d
    fields:
      rank:
        type: integer
""")
    assert check(rank=-40) == []
    assert check() == []
    assert len(check(rank="x")) == 1


# --- how the field is read --------------------------------------------------

def test_an_absent_field_reads_as_its_default(tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    assert lead_contract().reading("rank", {}) == [50]
    assert lead_contract().reading("rank", {"rank": 5}) == [5]


def test_the_record_page_states_the_type_range_and_default(
        tmp_path, monkeypatch):
    project(tmp_path, monkeypatch)
    line = next(l for l in contract.describe(lead_contract())
                if l.lstrip("- ").startswith("`rank`"))
    assert "whole number" in line
    assert "0" in line and "100" in line
    assert "absent means `50`" in line


def test_a_view_reads_the_default_and_can_sort_on_it(tmp_path, monkeypatch):
    root = project(tmp_path, monkeypatch, RANK + """
views:
  top:
    template: record/views.d/top.md.j2
    output: TOP.md
""")
    for n, rank in ((1, "rank: 80\n"), (2, ""), (3, "rank: 5\n")):
        write(root, f"record/leads.d/LEAD-00{n}.md",
              f"---\nstatus: Open\ntitle: 'Lead {n}'\ntags:\n- record\n"
              f"date: '2026-01-01'\n{rank}---\n\n# LEAD-00{n}: Lead {n}\n")
    write(root, "record/views.d/top.md.j2",
          "{% for d in docs('LEAD') | sort(attribute='rank') %}"
          "{{ d.code }}={{ d.rank }};{% endfor %}\n")
    adr_index.forget_documents()
    out = views.outputs()[root / "TOP.md"]
    # The link fixer spells each code as a link; the order is what is tested.
    plain = re.sub(r"\[([A-Z]+-\d+)\]\([^)]*\)", r"\1", out)
    assert "LEAD-003=5;LEAD-002=50;LEAD-001=80;" in plain


# --- the declaration --------------------------------------------------------

@pytest.mark.parametrize("spec, says", [
    ("type: decimal", "integer"),
    ("default: 5", "type"),
    ("min: 0", "type"),
    ("type: integer\n        default: five", "whole number"),
    ("type: integer\n        min: 10\n        max: 1", "min"),
    ("type: integer\n        max: 100\n        default: 500", "500"),
    ("type: integer\n        required: true\n        default: 1", "default"),
    ("type: integer\n        many: true", "many"),
])
def test_a_malformed_declaration_is_refused(tmp_path, monkeypatch, spec, says):
    project(tmp_path, monkeypatch, f"""
schemes:
  LEAD:
    dir: record/leads.d
    fields:
      rank:
        {spec}
""")
    with pytest.raises(ValueError, match=says):
        config.current()
