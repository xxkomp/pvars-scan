'''pvars command line interface.'''

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from typing import Iterable

from .scanner import FileScan, expand_paths, scan_file
from .store import ScanStore


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='pvars',
        description='Extract prompt variables and report unused declarations.',
    )
    parser.add_argument('paths', nargs='+', help='files, directories, or glob patterns')
    parser.add_argument('--strict', action='store_true', help='fail on unused declarations')
    parser.add_argument('--json', action='store_true', help='print JSON results')
    parser.add_argument('--db', default='.pvars.sqlite3', help='SQLite history file')
    parser.add_argument('--no-db', action='store_true', help='skip SQLite persistence')
    return parser


def _summary(results: Iterable[FileScan]) -> dict[str, int]:
    scans = list(results)
    names = {name for scan in scans for name in scan.used + scan.declared}
    return {
        'files': len(scans),
        'variables': len(names),
        'unused': sum(len(scan.unused) for scan in scans),
    }


def _render_text(results: Iterable[FileScan]) -> str:
    scans = list(results)
    lines: list[str] = []
    for scan in scans:
        lines.append(scan.path)
        lines.append('  declared  ' + (', '.join(scan.declared) or '-'))
        lines.append('  used      ' + (', '.join(scan.used) or '-'))
        lines.append('  unused    ' + (', '.join(scan.unused) or '-'))
    summary = _summary(scans)
    lines.append(
        f"{summary['files']} files, {summary['variables']} vars, {summary['unused']} unused"
    )
    return chr(10).join(lines)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    paths = expand_paths(args.paths)
    if not paths:
        print('pvars: no prompt files matched', file=sys.stderr)
        return 2

    try:
        results = [scan_file(path) for path in paths]
    except OSError as exc:
        print(f'pvars: {exc}', file=sys.stderr)
        return 2

    summary = _summary(results)
    payload: dict[str, object] = {
        'files': [scan.as_dict() for scan in results],
        'summary': summary,
    }

    if not args.no_db:
        try:
            with ScanStore(args.db) as store:
                payload['scan_id'] = store.record(results, args.strict)
        except sqlite3.Error as exc:
            print(f'pvars: store error: {exc}', file=sys.stderr)
            return 2

    if args.json:
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(_render_text(results))

    return 1 if args.strict and summary['unused'] else 0
