"""Command line entry point: ``python -X utf8 -m formal.cli check ...``."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from .graph import DATA_FILES, Graph, build_graph, collect_existing
from .rules import Finding, rule_names, run_rules


def build_parser() -> argparse.ArgumentParser:
    """Create the argument parser with the ``check`` command."""
    parser = argparse.ArgumentParser(
        prog="formal.cli",
        description="Formalization layer for Czech law: check the reference graph.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", help="run rules over the temporal graph")
    check.add_argument("--data", type=Path, default=Path("."), help="directory with the e-Sbírka dumps")
    check.add_argument("--rules", default="all", help="comma-separated rule names, or 'all'")
    check.add_argument("--out", type=Path, default=None, help="write findings as JSONL to this file")
    check.add_argument("--limit", type=int, default=None, help="only the first N references/amendments")
    check.add_argument(
        "--amendment-limit",
        type=int,
        default=None,
        help="only the first N amendment links (default: all)",
    )
    check.add_argument("--no-acts", action="store_true", help="skip 002 act citations")
    check.add_argument("--existence", action="store_true", help="also stream 003 to verify targets exist")
    check.add_argument("--progress", action="store_true", help="print progress heartbeats to stderr")
    check.add_argument("--max-findings", type=int, default=None, help="stop after N findings")
    return parser


def _write_finding(finding: Finding, out: object) -> None:
    print(json.dumps(finding.to_dict(), ensure_ascii=False), file=out)


def check(args: argparse.Namespace) -> int:
    """Run the selected rules and write findings.

    Returns:
        Process exit code: 0 on success, 1 if any error-severity finding was emitted.
    """
    data_dir: Path = args.data
    missing = [name for name in ("references",) if not (data_dir / DATA_FILES[name]).exists()]
    if missing:
        print(f"error: {data_dir} has no {', '.join(missing)} dump", file=sys.stderr)
        return 2
    progress = sys.stderr if args.progress else None
    graph: Graph = build_graph(
        data_dir,
        limit=args.limit,
        amendment_limit=args.amendment_limit,
        progress_stream=progress,
        with_acts=not args.no_acts,
        with_metadata=True,
    )
    if args.existence:
        collect_existing(data_dir, graph, progress_stream=progress)
    names = [name.strip() for name in args.rules.split(",") if name.strip()]
    known = set(rule_names())
    unknown = [name for name in names if name != "all" and name not in known]
    if unknown:
        print(f"error: unknown rule {unknown[0]!r}; known: {', '.join(rule_names())}", file=sys.stderr)
        return 2
    findings = run_rules(graph, names)
    counts: Counter[str] = Counter()
    severities: Counter[str] = Counter()
    total = 0
    out = open(args.out, "w", encoding="utf-8") if args.out else sys.stdout
    try:
        for finding in findings:
            _write_finding(finding, out)
            counts[finding.rule] += 1
            severities[finding.severity] += 1
            total += 1
            if args.max_findings is not None and total >= args.max_findings:
                break
    finally:
        if args.out:
            out.close()
    stats = graph.stats()
    print(
        f"graph: {stats['references']:,} references, {stats['provisions']:,} provisions, "
        f"{stats['amendments']:,} amendments",
        file=sys.stderr,
    )
    print(f"findings: {total}", file=sys.stderr)
    for name, count in counts.most_common():
        print(f"  {name}: {count}", file=sys.stderr)
    for severity, count in severities.most_common():
        print(f"  [{severity}]: {count}", file=sys.stderr)
    if args.out:
        print(f"written to {args.out}", file=sys.stderr)
    return 1 if severities.get("error") else 0


def main(argv: list[str] | None = None) -> int:
    """Parse arguments and dispatch the subcommand."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "check":
        return check(args)
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())