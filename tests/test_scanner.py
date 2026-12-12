import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from promptvars.cli import main
from promptvars.scanner import collect_names, parse_text, scan_files


PROMPT = '''@var zone = primary
@var record
@var ttl = 300
Use {{ zone }} for the zone and {{ record }} for the name.
The {{ missing }} value is not declared.
'''


class ParseTextTests(unittest.TestCase):
    def test_collects_declarations_and_references(self):
        report = parse_text(Path('dns.md'), PROMPT)
        self.assertEqual(report.declared_names, {'zone', 'record', 'ttl'})
        self.assertEqual(report.used_names, {'zone', 'record', 'missing'})
        self.assertEqual(report.unused_names, {'ttl'})
        self.assertEqual(report.unknown_names, {'missing'})
        self.assertEqual(len(report.declarations), 3)
        self.assertEqual(len(report.references), 3)

    def test_default_value_is_kept(self):
        report = parse_text(Path('dns.md'), PROMPT)
        defaults = {item.name: item.default for item in report.declarations}
        self.assertEqual(defaults['zone'], 'primary')
        self.assertIsNone(defaults['record'])
        self.assertEqual(defaults['ttl'], '300')

    def test_collect_names_unions_sorted_values(self):
        first = parse_text(
            Path('a.md'),
            '''@var alpha
@var gamma
{{ alpha }}
{{ delta }}
''',
        )
        second = parse_text(
            Path('b.md'),
            '''@var beta
{{ beta }}
''',
        )
        self.assertEqual(collect_names([first, second], 'unknown_names'), ['delta'])
        self.assertEqual(collect_names([first, second], 'unused_names'), ['gamma'])


class ScanFilesTests(unittest.TestCase):
    def test_reads_files_in_order(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            first = root / 'one.md'
            second = root / 'two.md'
            first.write_text(
                '''@var a
{{ a }}
''',
                encoding='utf-8',
            )
            second.write_text(
                '''@var b
{{ b }}
''',
                encoding='utf-8',
            )
            reports = scan_files([first, second])
        self.assertEqual([report.path.name for report in reports], ['one.md', 'two.md'])
        self.assertEqual([report.unused_names for report in reports], [set(), set()])


class CliTests(unittest.TestCase):
    def _write_prompt(self, root: Path) -> Path:
        path = root / 'dns.md'
        path.write_text(PROMPT, encoding='utf-8')
        return path

    def test_json_output_and_clean_exit(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write_prompt(Path(temp_dir))
            output = io.StringIO()
            with redirect_stdout(output):
                code = main([str(path), '--json'])
        payload = json.loads(output.getvalue())
        self.assertEqual(code, 0)
        self.assertFalse(payload['ok'])
        self.assertEqual(payload['unused'], ['ttl'])
        self.assertEqual(payload['unknown'], ['missing'])

    def test_strict_mode_returns_one(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = self._write_prompt(Path(temp_dir))
            with redirect_stdout(io.StringIO()):
                code = main([str(path), '--strict'])
        self.assertEqual(code, 1)

    def test_missing_file_returns_two(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            missing = Path(temp_dir) / 'missing.md'
            errors = io.StringIO()
            with redirect_stdout(io.StringIO()), redirect_stderr(errors):
                code = main([str(missing)])
        self.assertEqual(code, 2)
        self.assertIn('missing.md', errors.getvalue())
