'''Command-line interface for prompt variable scanning.'''

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from .scanner import FileReport, collect_names, scan_files


def build_parser() -> argparse.ArgumentParser:
    '''Create the pvars argument parser.'''
    parser = argparse.ArgumentParser(
        prog='pvars',
        description='Extract @var declarations and {{ placeholders }} from prompts.',
    )
    parser.add_argument('paths', nargs='+', type=Path, help='prompt files to scan')
    parser.add_argument(
        '--strict',
        action='store_true',
        help='exit 1 when unused or unknown variables are found',
    )
    parser.add_argument('--json', action='store_true', help='emit JSON instead of text')
    return parser


def _payload(reports: list[FileReport]) -> dict[str, object]:
    files = []
    for report in reports:
        files.append(
            {
                'path': str(report.path),
                'declared': sorted(report.declared_names),
                'used': sorted(report.used_names),
                'unused': sorted(report.unused_names),
                'unknown': sorted(report.unknown_names),
            }
        )
    unused = collect_names(reports, 'unused_names')
    unknown = collect_names(reports, 'unknown_names')
    return {
        'files': files,
        'unused': unused,
        'unknown': unknown,
        'ok': not unused and not unknown,
    }


def _text(reports: list[FileReport]) -> str:
    lines: list[str] = []
    for report in reports:
        lines.append(
            f'{report.path}: {len(report.declared_names)} declared, '
            f'{len(report.used_names)} used'
        )
        if report.unused_names:
            lines.append('  unused: ' + ', '.join(sorted(report.unused_names)))
        if report.unknown_names:
            lines.append('  unknown: ' + ', '.join(sorted(report.unknown_names)))
    if not reports:
        lines.append('no prompt files scanned')
    return chr(10).join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    '''Run the scanner and return a process exit code.'''
    args = build_parser().parse_args(argv)
    try:
        reports = scan_files(args.paths)
    except (OSError, UnicodeError) as exc:
        print(f'pvars: {exc}', file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(_payload(reports), indent=2, sort_keys=True))
    else:
        print(_text(reports))
    unused = collect_names(reports, 'unused_names')
    unknown = collect_names(reports, 'unknown_names')
    has_issues = bool(unused or unknown)
    return 1 if args.strict and has_issues else 0
