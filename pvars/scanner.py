'''Prompt variable extraction and declaration checks.'''

from __future__ import annotations

import glob
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

VAR_RE = re.compile(r'[$][{][ ]*([A-Za-z_][A-Za-z0-9_.]*)[ ]*[}]')
DECL_RE = re.compile(r'<!--[ ]*vars:[ ]*(.*?)[ ]*-->', re.IGNORECASE)
NAME_RE = re.compile(r'[A-Za-z_][A-Za-z0-9_.]*')


@dataclass(frozen=True)
class Use:
    name: str
    line: int
    column: int

    def as_dict(self) -> dict[str, object]:
        return {'name': self.name, 'line': self.line, 'column': self.column}


@dataclass(frozen=True)
class FileScan:
    path: str
    declared: tuple[str, ...]
    used: tuple[str, ...]
    unused: tuple[str, ...]
    uses: tuple[Use, ...]

    def as_dict(self) -> dict[str, object]:
        return {
            'path': self.path,
            'declared': list(self.declared),
            'used': list(self.used),
            'unused': list(self.unused),
            'uses': [use.as_dict() for use in self.uses],
        }


def _unique(values: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value not in seen:
            seen.add(value)
            result.append(value)
    return result


def scan_text(text: str, path: str = '<memory>') -> FileScan:
    uses: list[Use] = []
    for line_no, line in enumerate(text.splitlines(), 1):
        for match in VAR_RE.finditer(line):
            uses.append(Use(match.group(1), line_no, match.start(1) + 1))

    declared = _unique(
        name
        for match in DECL_RE.finditer(text)
        for name in NAME_RE.findall(match.group(1))
    )
    used = _unique(use.name for use in uses)
    unused = [name for name in declared if name not in used]
    return FileScan(
        path=path,
        declared=tuple(declared),
        used=tuple(used),
        unused=tuple(unused),
        uses=tuple(uses),
    )


def scan_file(path: Path) -> FileScan:
    text = path.read_text(encoding='utf-8')
    return scan_text(text, str(path))


def expand_paths(patterns: Iterable[str]) -> list[Path]:
    found: list[Path] = []
    for raw in patterns:
        path = Path(raw)
        if any(ch in raw for ch in '*?['):
            matches = [Path(item) for item in glob.glob(raw, recursive=True)]
        elif path.is_dir():
            matches = sorted(path.glob('*.md'))
        else:
            matches = [path]
        for item in matches:
            if item.is_file() and item not in found:
                found.append(item)
    return found
