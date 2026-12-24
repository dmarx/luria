# tests/test_views_shim.py
"""`luria.views._Record` stays importable for the mantle luria's CI pins,
which reads it to say what luria writes (ADR-171)."""
from luria import config, views


def test_the_record_says_what_luria_writes(project):
    config.reset()
    record = views._Record(project / "CLAUDE.md")
    [adr] = record.schemes()
    assert (adr.prefix, adr.dir, adr.output, adr.render) == ("ADR", "record/decisions.d", "", "")
    assert record.chains() == [] and record.views() == []
    assert record.paths().record == "docs/record.md"
    assert views._environment().get_template("luria:record.md.j2")
