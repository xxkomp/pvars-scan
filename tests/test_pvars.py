import tempfile
import unittest
from pathlib import Path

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


if __name__ == '__main__':
    unittest.main()
