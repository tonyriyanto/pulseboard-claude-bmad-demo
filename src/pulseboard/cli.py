"""Command-line interface for PulseBoard."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence

from pulseboard.evaluator import build_view_model
from pulseboard.loader import load_board_data, load_delivered_stories
from pulseboard.renderer import write_dashboard


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pulseboard",
        description="Generate the static PulseBoard KPI & Status dashboard.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    build_cmd = subparsers.add_parser("build", help="Generate dist/index.html")
    build_cmd.add_argument(
        "--data",
        type=Path,
        default=Path("data/metrics.yaml"),
        help="Path to metrics YAML file (default: data/metrics.yaml)",
    )
    build_cmd.add_argument(
        "--stories",
        type=Path,
        default=Path("docs/stories"),
        help="Directory containing BMAD stories (default: docs/stories)",
    )
    build_cmd.add_argument(
        "--templates",
        type=Path,
        default=Path("templates"),
        help="Directory containing Jinja2 templates (default: templates)",
    )
    build_cmd.add_argument(
        "--output",
        type=Path,
        default=Path("dist"),
        help="Output directory for generated site (default: dist)",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "build":
        board = load_board_data(args.data)
        stories = load_delivered_stories(args.stories)
        view_model = build_view_model(board, stories)
        output_file = write_dashboard(view_model, args.templates, args.output)
        print(
            f"PulseBoard generated: {output_file} "
            f"({view_model.summary.total} KPIs, {len(view_model.delivered_stories)} BMAD stories)"
        )
        return 0

    return 1
