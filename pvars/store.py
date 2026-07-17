'''SQLite scan history for pvars.'''

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from .scanner import FileScan

SCHEMA = '''
CREATE TABLE IF NOT EXISTS scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    file_count INTEGER NOT NULL,
    variable_count INTEGER NOT NULL,
    unused_count INTEGER NOT NULL,
    strict INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS variables (
    scan_id INTEGER NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
    path TEXT NOT NULL,
    name TEXT NOT NULL,
    declared INTEGER NOT NULL,
    used INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_variables_scan ON variables(scan_id);
'''


class ScanStore:
    def __init__(self, path: str) -> None:
        if path != ':memory:':
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(path)
        self.conn.executescript(SCHEMA)

    def __enter__(self) -> 'ScanStore':
        return self

    def __exit__(self, *exc: object) -> None:
        self.conn.close()

    def record(self, results: Iterable[FileScan], strict: bool) -> int:
        scans = list(results)
        stamp = datetime.now(timezone.utc).isoformat(timespec='seconds')
        variable_count = len({name for scan in scans for name in scan.used + scan.declared})
        unused_count = sum(len(scan.unused) for scan in scans)
        cursor = self.conn.execute(
            'INSERT INTO scans (created_at, file_count, variable_count, unused_count, strict) '
            'VALUES (?, ?, ?, ?, ?)',
            (stamp, len(scans), variable_count, unused_count, int(strict)),
        )
        scan_id = int(cursor.lastrowid)
        rows = []
        for scan in scans:
            for name in scan.declared:
                rows.append((scan_id, scan.path, name, 1, int(name in scan.used)))
            for name in scan.used:
                if name not in scan.declared:
                    rows.append((scan_id, scan.path, name, 0, 1))
        self.conn.executemany(
            'INSERT INTO variables (scan_id, path, name, declared, used) VALUES (?, ?, ?, ?, ?)',
            rows,
        )
        self.conn.commit()
        return scan_id
