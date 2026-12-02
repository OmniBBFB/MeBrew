"""Storage tools for the MeBrew skill; serve remains read-only."""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

from .report import render
from .store import append, home, inspect, project, read_all


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    write = commands.add_parser('record', help='skill recording backend; JSON from stdin or file')
    write.add_argument('--input', default='-')
    write.add_argument('--cwd', default=str(Path.cwd()))
    search = commands.add_parser('search')
    search.add_argument('--query', default='')
    search.add_argument('--region')
    show = commands.add_parser('inspect')
    show.add_argument('path')
    report = commands.add_parser('report')
    report.add_argument('--date', type=date.fromisoformat, default=date.today())
    report.add_argument('--period', choices=['daily', 'weekly'], default='daily')
    report.add_argument('--style', choices=['report', 'journal'], default='report')
    report.add_argument('--region')
    report.add_argument('--output', type=Path)
    args = parser.parse_args()
    root = home()
    try:
        if args.command == 'record':
            payload = json.load(sys.stdin) if args.input == '-' else json.loads(Path(args.input).read_text())
            print(append(root, payload, args.cwd))
        elif args.command == 'search':
            facts = project(read_all(root))
            terms = args.query.casefold().split()
            result = [r for r in facts if all(t in json.dumps(r, ensure_ascii=False).casefold() for t in terms) and (args.region is None or args.region in r['regions'])]
            print(json.dumps(result, ensure_ascii=False, indent=2))
        elif args.command == 'inspect':
            print(json.dumps(inspect(root, args.path), ensure_ascii=False, indent=2))
        else:
            text = render(read_all(root), args.date, args.period, args.style, args.region)
            if args.output:
                args.output.parent.mkdir(parents=True, exist_ok=True)
                args.output.write_text(text, encoding='utf-8')
                print(args.output)
            else:
                print(text, end='')
    except (ValueError, KeyError, OSError, TypeError) as exc:
        parser.exit(2, f'MeBrew: {exc}\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
