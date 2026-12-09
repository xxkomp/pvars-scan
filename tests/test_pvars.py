import io
import json
import sqlite3
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from pvars.cli import main
from pvars.scanner import expand_paths, scan_text


class ScannerTest(unittest.TestCase):
    def test_extracts_braced_names(self):
        scan = scan_text('Hi ${ name } and ${user.id}.\nAgain ${name}.')
        self.assertEqual(scan.used, ('name', 'user.id'))
        self.assertEqual(scan.uses[0].line, 1)
        self.assertEqual(scan.uses[1].line, 1)

    def test_declared_unused_names(self):
        scan = scan_text('<!-- vars: tone, audience -->\nWrite for ${tone}.\n')
        self.assertEqual(scan.declared, ('tone', 'audience'))
        self.assertEqual(scan.used, ('tone',))
        self.assertEqual(scan.unused, ('audience',))

    def test_multiple_declaration_comments(self):
        scan = scan_text('<!-- vars: tone -->\n<!-- vars: audience -->\n${tone}\n')
        self.assertEqual(scan.declared, ('tone', 'audience'))
        self.assertEqual(scan.unused, ('audience',))

    def test_no_declaration_has_no_unused(self):
        scan = scan_text('Only ${product} here.')
        self.assertEqual(scan.declared, ())
        self.assertEqual(scan.unused, ())

    def test_expand_paths_reads_markdown_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'a.md').write_text('${x}', encoding='utf-8')
            (root / 'b.txt').write_text('${y}', encoding='utf-8')
            found = expand_paths([str(root)])
            self.assertEqual([item.name for item in found], ['a.md'])


class CliTest(unittest.TestCase):
    def _prompt(self, root: Path, name: str, text: str) -> Path:
        path = root / name
        path.write_text(text, encoding='utf-8')
        return path

    def test_strict_exit_one_on_unused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._prompt(Path(tmp), 'a.md', '<!-- vars: tone, audience -->\n${tone}\n')
            out = io.StringIO()
            with redirect_stdout(out):
                code = main([str(path), '--strict', '--db', ':memory:'])
            self.assertEqual(code, 1)
            self.assertIn('unused    audience', out.getvalue())

    def test_json_mode_without_database(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._prompt(Path(tmp), 'a.md', '<!-- vars: tone -->\n${tone}\n')
            out = io.StringIO()
            with redirect_stdout(out):
                code = main([str(path), '--json', '--no-db'])
            payload = json.loads(out.getvalue())
            self.assertEqual(code, 0)
            self.assertEqual(payload['summary']['unused'], 0)
            self.assertEqual(payload['files'][0]['used'], ['tone'])

    def test_store_records_scan(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = self._prompt(root, 'a.md', '<!-- vars: tone -->\n${tone}\n')
            db = root / 'scan.sqlite3'
            code = main([str(path), '--db', str(db)])
            self.assertEqual(code, 0)
            with sqlite3.connect(db) as conn:
                rows = conn.execute('select file_count, unused_count from scans').fetchall()
            self.assertEqual(rows, [(1, 0)])

    def test_missing_path_exits_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / 'nope.md'
            err = io.StringIO()
            with redirect_stderr(err):
                code = main([str(missing), '--no-db'])
            self.assertEqual(code, 2)
            self.assertIn('no prompt files matched', err.getvalue())


if __name__ == '__main__':
    unittest.main()
