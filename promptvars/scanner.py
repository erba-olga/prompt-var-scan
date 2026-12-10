'''Scan prompt files for declared and referenced template variables.'''

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


def _is_name(value: str) -> bool:
    '''Return True when value is a simple ASCII template variable name.'''
    if not value or not value.isascii():
        return False
    if not (value[0].isalpha() or value[0] == '_'):
        return False
    return all(char.isalnum() or char == '_' for char in value)


@dataclass(frozen=True)
class Declaration:
    '''A single @var declaration in a prompt file.'''

    name: str
    line: int
    default: str | None = None


@dataclass(frozen=True)
class Reference:
    '''A single {{ name }} placeholder in a prompt file.'''

    name: str
    line: int


@dataclass
class FileReport:
    '''Declarations and references collected from one prompt file.'''

    path: Path
    declarations: list[Declaration] = field(default_factory=list)
    references: list[Reference] = field(default_factory=list)

    @property
    def declared_names(self) -> set[str]:
        return {item.name for item in self.declarations}

    @property
    def used_names(self) -> set[str]:
        return {item.name for item in self.references}

    @property
    def unused_names(self) -> set[str]:
        return self.declared_names - self.used_names

    @property
    def unknown_names(self) -> set[str]:
        return self.used_names - self.declared_names


def _parse_declaration(line: str, line_number: int) -> Declaration | None:
    '''Parse one @var declaration line, returning None for other lines.'''
    stripped = line.strip()
    if not stripped.startswith('@var '):
        return None
    body = stripped[5:].strip()
    if not body:
        return None
    name_part, separator, default_part = body.partition('=')
    name = name_part.strip()
    if not _is_name(name):
        return None
    default = default_part.strip() if separator else None
    return Declaration(name=name, line=line_number, default=default)


def _iter_placeholders(line: str):
    '''Yield variable names found in {{ ... }} placeholders on one line.'''
    cursor = 0
    while True:
        start = line.find('{{', cursor)
        if start == -1:
            return
        end = line.find('}}', start + 2)
        if end == -1:
            return
        name = line[start + 2 : end].strip()
        if _is_name(name):
            yield name
        cursor = end + 2


def parse_text(path: Path, text: str) -> FileReport:
    '''Parse prompt text and return declarations plus placeholder references.'''
    report = FileReport(path=path)
    for line_number, line in enumerate(text.splitlines(), start=1):
        declaration = _parse_declaration(line, line_number)
        if declaration is not None:
            report.declarations.append(declaration)
        for name in _iter_placeholders(line):
            report.references.append(Reference(name=name, line=line_number))
    return report


def scan_files(paths: list[Path]) -> list[FileReport]:
    '''Read and parse each prompt file in order.'''
    reports: list[FileReport] = []
    for path in paths:
        text = path.read_text(encoding='utf-8')
        reports.append(parse_text(path, text))
    return reports


def collect_names(reports: list[FileReport], attribute: str) -> list[str]:
    '''Return a sorted union of a report name set across files.'''
    names: set[str] = set()
    for report in reports:
        names.update(getattr(report, attribute))
    return sorted(names)
