#!/usr/bin/env python3
"""Calculate IELTS task and weighted Writing band estimates."""

from __future__ import annotations

import argparse
import json
from decimal import Decimal, InvalidOperation, ROUND_FLOOR


HALF = Decimal("0.5")
QUARTER = Decimal("0.25")
THREE_QUARTERS = Decimal("0.75")
MIN_BAND = Decimal("0")
MAX_BAND = Decimal("9")


def parse_band(value: str) -> Decimal:
    try:
        band = Decimal(value)
    except InvalidOperation as exc:
        raise argparse.ArgumentTypeError(f"invalid band: {value}") from exc

    if band < MIN_BAND or band > MAX_BAND:
        raise argparse.ArgumentTypeError("bands must be between 0 and 9")
    if band % HALF != 0:
        raise argparse.ArgumentTypeError("bands must use whole or half-band increments")
    return band


def round_to_half_band(score: Decimal) -> Decimal:
    base = score.to_integral_value(rounding=ROUND_FLOOR)
    fraction = score - base
    if fraction < QUARTER:
        rounded = base
    elif fraction < THREE_QUARTERS:
        rounded = base + HALF
    else:
        rounded = base + Decimal("1")
    return min(MAX_BAND, max(MIN_BAND, rounded))


def decimal_text(value: Decimal, places: int | None = None) -> str:
    if places is not None:
        return f"{value:.{places}f}"
    return f"{value:.1f}"


def task_result(scores: list[Decimal]) -> dict[str, object]:
    raw = sum(scores) / Decimal("4")
    rounded = round_to_half_band(raw)
    labels = [
        "task_achievement_or_response",
        "coherence_and_cohesion",
        "lexical_resource",
        "grammatical_range_and_accuracy",
    ]
    return {
        "calculation": "task",
        "criteria": {label: decimal_text(score) for label, score in zip(labels, scores)},
        "raw_average": decimal_text(raw, 3),
        "rounded_task_band": decimal_text(rounded),
    }


def writing_result(task1: Decimal, task2: Decimal) -> dict[str, object]:
    raw = (task1 + Decimal("2") * task2) / Decimal("3")
    rounded = round_to_half_band(raw)
    return {
        "calculation": "full-writing",
        "task1_band": decimal_text(task1),
        "task2_band": decimal_text(task2),
        "formula": "(task1 + 2 * task2) / 3",
        "raw_weighted_average": decimal_text(raw, 3),
        "rounded_writing_band": decimal_text(rounded),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Calculate IELTS Writing band estimates.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    task_parser = subparsers.add_parser("task", help="Average four criterion bands")
    task_parser.add_argument("scores", nargs=4, type=parse_band, metavar="BAND")
    task_parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON")

    writing_parser = subparsers.add_parser("writing", help="Weight Task 2 twice")
    writing_parser.add_argument("--task1", required=True, type=parse_band)
    writing_parser.add_argument("--task2", required=True, type=parse_band)
    writing_parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.command == "task":
        result = task_result(args.scores)
    else:
        result = writing_result(args.task1, args.task2)

    print(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=2 if args.pretty else None,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
