# luria/views.py
"""What luria 2.x's view templates read about the record, kept for mantle.

luria 3.0 renders no declared views (ADR-171), so the Jinja view machinery
is gone. mantle's `record_meta` (at the commit luria's CI pins) still reads
`views._Record(path)` to say what luria writes: `.paths()`, `.schemes()`,
`.journals()`, `.chains()` and `.views()`. This is that record, read off
the config, with the same fields; `_environment` and `shipped` are
luria's own template sandbox (`templating`). Delete once no mantle that
luria pins imports it.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .config import current
from .templating import shipped


@dataclass(frozen=True)
class SchemeInfo:
    prefix: str
    title: str
    blurb: str
    dir: str
    output: str
    render: str = ""


@dataclass(frozen=True)
class OutputInfo:
    name: str
    title: str
    output: str


@dataclass(frozen=True)
class PathsInfo:
    docs: str
    reports: str
    record: str
    configuration: str


@dataclass(frozen=True)
class JournalInfo:
    name: str
    title: str
    blurb: str
    dir: str
    output: str


class _Record:
    """The record as a 2.x view template read it, for an output at `path`."""

    def __init__(self, path: Path | None = None) -> None:
        self.cfg = current()
        self.path = path

    def schemes(self) -> list[SchemeInfo]:
        return [SchemeInfo(s.prefix, str(s.title or ""), str(s.blurb or "").strip(),
                           self.cfg.rel(s.dir), self.cfg.rel(s.output) if s.output else "",
                           s.render)
                for s in self.cfg.schemes.values()]

    def chains(self) -> list[OutputInfo]:
        return []                       # luria 3.0 writes no chain page

    def views(self) -> list[OutputInfo]:
        return []                       # nor a declared view

    def paths(self) -> PathsInfo:
        return PathsInfo(self.cfg.rel(self.cfg.docs), "",  # luria 3.0 writes no reports
                        
                         self.cfg.rel(self.cfg.record_doc), self.cfg.rel(self.cfg.config_doc))

    def journals(self) -> list[JournalInfo]:
        return [JournalInfo(j.name, str(j.title or ""), str(j.blurb or "").strip(),
                            self.cfg.rel(j.dir), self.cfg.rel(j.output))
                for j in self.cfg.journals.values()]


def _environment():
    """luria's own template sandbox, as `record_doc` renders in."""
    return shipped("luria:record.md.j2").environment


__all__ = ["_Record", "_environment", "shipped"]
