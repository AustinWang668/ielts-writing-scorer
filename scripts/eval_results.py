#!/usr/bin/env python3
"""Evaluate IELTS band predictions against a source-only official sample manifest."""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any


HALF = Decimal("0.5")
MIN_BAND = Decimal("0")
MAX_BAND = Decimal("9")


class EvaluationError(ValueError):
    """Raised when an evaluation input is invalid."""


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise EvaluationError(f"cannot read {path}: {exc}") from exc


def parse_band(value: Any, label: str) -> Decimal:
    try:
        band = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise EvaluationError(f"{label} is not a valid band: {value!r}") from exc
    if band < MIN_BAND or band > MAX_BAND:
        raise EvaluationError(f"{label} must be between 0 and 9")
    if band % HALF != 0:
        raise EvaluationError(f"{label} must use whole or half-band increments")
    return band


def require_list(payload: Any, key: str, label: str) -> list[Any]:
    if not isinstance(payload, dict) or not isinstance(payload.get(key), list):
        raise EvaluationError(f"{label} must contain a '{key}' list")
    return payload[key]


def index_manifest(payload: Any) -> dict[str, dict[str, Any]]:
    cases = require_list(payload, "cases", "manifest")
    indexed: dict[str, dict[str, Any]] = {}
    for position, case in enumerate(cases, start=1):
        if not isinstance(case, dict):
            raise EvaluationError(f"manifest case {position} must be an object")
        case_id = case.get("id")
        if not isinstance(case_id, str) or not case_id:
            raise EvaluationError(f"manifest case {position} has no valid id")
        if case_id in indexed:
            raise EvaluationError(f"duplicate manifest case id: {case_id}")
        for field in ("test_type", "task"):
            if not isinstance(case.get(field), str) or not case[field]:
                raise EvaluationError(f"manifest case {case_id} has no valid {field}")
        parse_band(case.get("official_band"), f"official band for {case_id}")
        indexed[case_id] = case
    if not indexed:
        raise EvaluationError("manifest contains no cases")
    return indexed


def index_predictions(payload: Any, manifest: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    predictions = require_list(payload, "predictions", "predictions file")
    indexed: dict[str, dict[str, Any]] = {}
    for position, prediction in enumerate(predictions, start=1):
        if not isinstance(prediction, dict):
            raise EvaluationError(f"prediction {position} must be an object")
        case_id = prediction.get("case_id")
        if not isinstance(case_id, str) or not case_id:
            raise EvaluationError(f"prediction {position} has no valid case_id")
        if case_id not in manifest:
            raise EvaluationError(f"prediction refers to unknown case: {case_id}")
        if case_id in indexed:
            raise EvaluationError(f"duplicate prediction for case: {case_id}")
        parse_band(prediction.get("estimated_band"), f"estimated band for {case_id}")
        quotes = prediction.get("evidence_quotes", [])
        if not isinstance(quotes, list) or not all(isinstance(item, str) and item for item in quotes):
            raise EvaluationError(f"evidence_quotes for {case_id} must be a list of non-empty strings")
        indexed[case_id] = prediction
    return indexed


def verify_evidence(prediction: dict[str, Any], predictions_dir: Path) -> dict[str, Any]:
    quotes: list[str] = prediction.get("evidence_quotes", [])
    response_file = prediction.get("response_file")
    if not response_file:
        return {
            "status": "not-run",
            "quote_count": len(quotes),
            "matched_quotes": 0,
            "reason": "no response_file supplied",
        }
    if not isinstance(response_file, str):
        raise EvaluationError("response_file must be a string when supplied")
    path = Path(response_file)
    if not path.is_absolute():
        path = predictions_dir / path
    try:
        response = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        return {
            "status": "failed",
            "quote_count": len(quotes),
            "matched_quotes": 0,
            "reason": f"cannot read response_file: {exc}",
        }
    matched = [quote for quote in quotes if quote in response]
    status = "passed" if quotes and len(matched) == len(quotes) else "failed"
    return {
        "status": status,
        "quote_count": len(quotes),
        "matched_quotes": len(matched),
        "unmatched_quotes": [quote for quote in quotes if quote not in response],
    }


def decimal_number(value: Decimal) -> float:
    return float(value.quantize(Decimal("0.001")))


def summarise_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {"count": 0, "mae": None, "within_0_5_rate": None, "exact_rate": None}
    differences = [Decimal(str(row["absolute_error"])) for row in rows]
    count = Decimal(len(rows))
    return {
        "count": len(rows),
        "mae": decimal_number(sum(differences) / count),
        "within_0_5_rate": decimal_number(
            Decimal(sum(difference <= HALF for difference in differences)) / count
        ),
        "exact_rate": decimal_number(
            Decimal(sum(difference == 0 for difference in differences)) / count
        ),
    }


def evaluate(
    manifest_payload: Any,
    predictions_payload: Any,
    predictions_dir: Path,
) -> dict[str, Any]:
    manifest = index_manifest(manifest_payload)
    predictions = index_predictions(predictions_payload, manifest)
    rows: list[dict[str, Any]] = []
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for case_id, prediction in predictions.items():
        case = manifest[case_id]
        official = parse_band(case["official_band"], f"official band for {case_id}")
        estimated = parse_band(prediction["estimated_band"], f"estimated band for {case_id}")
        row = {
            "case_id": case_id,
            "test_type": case["test_type"],
            "task": case["task"],
            "official_band": float(official),
            "estimated_band": float(estimated),
            "absolute_error": float(abs(estimated - official)),
            "evidence": verify_evidence(prediction, predictions_dir),
        }
        rows.append(row)
        groups[f"{case['test_type']}:{case['task']}"].append(row)

    evidence_counts = defaultdict(int)
    for row in rows:
        evidence_counts[row["evidence"]["status"]] += 1

    return {
        "summary": {
            **summarise_rows(rows),
            "manifest_cases": len(manifest),
            "submitted_predictions": len(predictions),
            "missing_case_ids": sorted(set(manifest) - set(predictions)),
            "evidence_checks": dict(sorted(evidence_counts.items())),
        },
        "by_group": {key: summarise_rows(value) for key, value in sorted(groups.items())},
        "cases": rows,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Compare Skill band predictions with official sample bands."
    )
    parser.add_argument(
        "--manifest",
        default="evals/official-sources.json",
        help="source-only official sample manifest",
    )
    parser.add_argument("--predictions", required=True, help="JSON predictions file")
    parser.add_argument("--require-complete", action="store_true")
    parser.add_argument("--require-evidence-files", action="store_true")
    parser.add_argument(
        "--minimum-within-half",
        type=float,
        help="fail when the share within 0.5 band is below this 0-1 threshold",
    )
    parser.add_argument("--pretty", action="store_true")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.minimum_within_half is not None and not 0 <= args.minimum_within_half <= 1:
        print("error: --minimum-within-half must be between 0 and 1", file=sys.stderr)
        return 2

    manifest_path = Path(args.manifest)
    predictions_path = Path(args.predictions)
    try:
        result = evaluate(
            load_json(manifest_path),
            load_json(predictions_path),
            predictions_path.resolve().parent,
        )
    except EvaluationError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(json.dumps(result, ensure_ascii=False, indent=2 if args.pretty else None, sort_keys=True))

    summary = result["summary"]
    if args.require_complete and summary["missing_case_ids"]:
        return 1
    if args.require_evidence_files and summary["evidence_checks"].get("not-run", 0):
        return 1
    if args.require_evidence_files and summary["evidence_checks"].get("failed", 0):
        return 1
    if args.minimum_within_half is not None:
        if summary["within_0_5_rate"] is None:
            return 1
        if summary["within_0_5_rate"] < args.minimum_within_half:
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
