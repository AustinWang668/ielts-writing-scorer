#!/usr/bin/env python3
"""Validate structured IELTS score JSON against its exact source response."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from band_score import round_to_half_band
from text_stats import analyze


CRITERIA = (
    "task_achievement_or_response",
    "coherence_and_cohesion",
    "lexical_resource",
    "grammatical_range_and_accuracy",
)
TASK_MINIMUMS = {"academic-1": 150, "general-1": 150, "task-2": 250}
CATEGORY_PREFIXES = {
    "task": ("TA", "TR"),
    "coherence": ("CC",),
    "lexical": ("L",),
    "grammar": ("G",),
    "unclear": ("?",),
}


class InputError(ValueError):
    """Raised when a file or top-level input cannot be read."""


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise InputError(f"cannot read result JSON {path}: {exc}") from exc


def read_response(path: Path) -> str:
    try:
        return path.read_bytes().decode("utf-8")
    except (OSError, UnicodeError) as exc:
        raise InputError(f"cannot read UTF-8 response {path}: {exc}") from exc


def as_decimal_band(value: Any, label: str, errors: list[str]) -> Decimal | None:
    try:
        band = Decimal(str(value))
    except (InvalidOperation, ValueError):
        errors.append(f"{label} is not numeric")
        return None
    if band < 0 or band > 9 or band % Decimal("0.5") != 0:
        errors.append(f"{label} must be a whole or half band between 0 and 9")
        return None
    return band


def require_object(value: Any, label: str, errors: list[str]) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        errors.append(f"{label} must be an object")
        return None
    return value


def find_occurrence(text: str, quote: str, occurrence: int) -> tuple[int, int] | None:
    if not quote or occurrence < 1:
        return None
    start = -1
    search_from = 0
    for _ in range(occurrence):
        start = text.find(quote, search_from)
        if start < 0:
            return None
        search_from = start + 1
    return start, start + len(quote)


def validate_span(
    span: Any,
    label: str,
    response: str,
    errors: list[str],
    resolved: list[dict[str, Any]],
) -> None:
    item = require_object(span, label, errors)
    if item is None:
        return
    quote = item.get("quote")
    occurrence = item.get("occurrence")
    if not isinstance(quote, str) or not quote:
        errors.append(f"{label}.quote must be a non-empty string")
        return
    if not isinstance(occurrence, int) or isinstance(occurrence, bool) or occurrence < 1:
        errors.append(f"{label}.occurrence must be a positive integer")
        return
    positions = find_occurrence(response, quote, occurrence)
    if positions is None:
        errors.append(f"{label} does not exactly match occurrence {occurrence} in the response")
        return
    resolved.append({"label": label, "start": positions[0], "end": positions[1]})


def validate_task(
    task: Any,
    test_type: str,
    response: str,
    label: str,
    errors: list[str],
    resolved: list[dict[str, Any]],
) -> Decimal | None:
    item = require_object(task, label, errors)
    if item is None:
        return None

    task_type = item.get("task_type")
    if task_type not in TASK_MINIMUMS:
        errors.append(f"{label}.task_type is invalid")
        return None
    if task_type == "academic-1" and test_type != "academic":
        errors.append(f"{label}.task_type academic-1 requires test_type academic")
    if task_type == "general-1" and test_type != "general-training":
        errors.append(f"{label}.task_type general-1 requires test_type general-training")

    expected_hash = hashlib.sha256(response.encode("utf-8")).hexdigest()
    if item.get("response_sha256") != expected_hash:
        errors.append(f"{label}.response_sha256 does not match the supplied response")

    stats = analyze(response, task_type)
    word_count = require_object(item.get("word_count"), f"{label}.word_count", errors)
    if word_count is not None:
        expected_values = {
            "estimate": stats["word_count_estimate"],
            "minimum": stats["minimum_words"],
            "meets_minimum": stats["meets_minimum"],
        }
        for field, expected in expected_values.items():
            if word_count.get(field) != expected:
                errors.append(f"{label}.word_count.{field} must equal {expected!r}")

    completeness = require_object(item.get("completeness"), f"{label}.completeness", errors)
    rateable = completeness.get("task_score_rateable") if completeness else None
    if not isinstance(rateable, bool):
        errors.append(f"{label}.completeness.task_score_rateable must be boolean")
        rateable = False

    criteria = require_object(item.get("criteria"), f"{label}.criteria", errors)
    scores: list[Decimal] = []
    if criteria is not None:
        for criterion_name in CRITERIA:
            criterion = require_object(
                criteria.get(criterion_name),
                f"{label}.criteria.{criterion_name}",
                errors,
            )
            if criterion is None:
                continue
            score = criterion.get("score")
            if score is None:
                if rateable or criterion_name != "task_achievement_or_response":
                    errors.append(f"{label}.criteria.{criterion_name}.score may be null only for an unrateable task criterion")
            else:
                parsed = as_decimal_band(score, f"{label}.criteria.{criterion_name}.score", errors)
                if parsed is not None:
                    scores.append(parsed)
            evidence = criterion.get("evidence")
            if not isinstance(evidence, list):
                errors.append(f"{label}.criteria.{criterion_name}.evidence must be an array")
            else:
                for index, span in enumerate(evidence):
                    validate_span(
                        span,
                        f"{label}.criteria.{criterion_name}.evidence[{index}]",
                        response,
                        errors,
                        resolved,
                    )

    task_band = item.get("task_band")
    confidence = item.get("confidence_range")
    rounded: Decimal | None = None
    if rateable and len(scores) == 4:
        raw = sum(scores) / Decimal("4")
        rounded = round_to_half_band(raw)
        band_object = require_object(task_band, f"{label}.task_band", errors)
        if band_object is not None:
            try:
                recorded_raw = Decimal(str(band_object.get("raw_average")))
            except (InvalidOperation, ValueError):
                errors.append(f"{label}.task_band.raw_average is invalid")
            else:
                if abs(recorded_raw - raw) > Decimal("0.001"):
                    errors.append(f"{label}.task_band.raw_average must equal {raw}")
            recorded_rounded = as_decimal_band(
                band_object.get("rounded"), f"{label}.task_band.rounded", errors
            )
            if recorded_rounded is not None and recorded_rounded != rounded:
                errors.append(f"{label}.task_band.rounded must equal {rounded}")
        confidence_object = require_object(confidence, f"{label}.confidence_range", errors)
        if confidence_object is not None:
            lower = as_decimal_band(confidence_object.get("lower"), f"{label}.confidence_range.lower", errors)
            upper = as_decimal_band(confidence_object.get("upper"), f"{label}.confidence_range.upper", errors)
            if lower is not None and upper is not None:
                if lower > upper:
                    errors.append(f"{label}.confidence_range lower exceeds upper")
                if not lower <= rounded <= upper:
                    errors.append(f"{label}.confidence_range must contain the rounded task band")
    elif task_band is not None or confidence is not None:
        errors.append(f"{label}.task_band and confidence_range must be null when the task is not fully rateable")

    annotations = item.get("annotations")
    seen_ids: set[str] = set()
    if not isinstance(annotations, list):
        errors.append(f"{label}.annotations must be an array")
    else:
        for index, annotation in enumerate(annotations):
            annotation_label = f"{label}.annotations[{index}]"
            annotation_object = require_object(annotation, annotation_label, errors)
            if annotation_object is None:
                continue
            annotation_id = annotation_object.get("id")
            category = annotation_object.get("category")
            if not isinstance(annotation_id, str) or not annotation_id:
                errors.append(f"{annotation_label}.id must be a non-empty string")
            elif annotation_id in seen_ids:
                errors.append(f"{annotation_label}.id is duplicated")
            else:
                seen_ids.add(annotation_id)
            prefixes = CATEGORY_PREFIXES.get(category)
            if prefixes is None:
                errors.append(f"{annotation_label}.category is invalid")
            elif isinstance(annotation_id, str) and not annotation_id.startswith(prefixes):
                errors.append(f"{annotation_label}.id does not match category {category}")
            validate_span(annotation_object, annotation_label, response, errors, resolved)

    return rounded


def validate_result(payload: Any, responses: dict[str, str]) -> dict[str, Any]:
    errors: list[str] = []
    resolved: list[dict[str, Any]] = []
    root = require_object(payload, "result", errors)
    if root is None:
        return {"valid": False, "errors": errors, "resolved_spans": resolved}

    if root.get("schema_version") != "1.0":
        errors.append("result.schema_version must equal '1.0'")
    if not isinstance(root.get("skill_version"), str) or not root.get("skill_version"):
        errors.append("result.skill_version must be a non-empty string")
    if not isinstance(root.get("disclaimer"), str) or not root.get("disclaimer"):
        errors.append("result.disclaimer must be a non-empty string")
    test_type = root.get("test_type")
    if test_type not in {"academic", "general-training"}:
        errors.append("result.test_type is invalid")
        test_type = "academic"

    result_type = root.get("result_type")
    if result_type == "single-task":
        response = responses.get("response")
        if response is None:
            errors.append("a single-task result requires --response")
        else:
            validate_task(root.get("task"), test_type, response, "result.task", errors, resolved)
    elif result_type == "full-writing":
        task1_response = responses.get("task1")
        task2_response = responses.get("task2")
        if task1_response is None or task2_response is None:
            errors.append("a full-writing result requires --task1-response and --task2-response")
        else:
            task1 = root.get("task1")
            task2 = root.get("task2")
            task1_band = validate_task(task1, test_type, task1_response, "result.task1", errors, resolved)
            task2_band = validate_task(task2, test_type, task2_response, "result.task2", errors, resolved)
            expected_task1 = "academic-1" if test_type == "academic" else "general-1"
            if isinstance(task1, dict) and task1.get("task_type") != expected_task1:
                errors.append(f"result.task1.task_type must be {expected_task1}")
            if isinstance(task2, dict) and task2.get("task_type") != "task-2":
                errors.append("result.task2.task_type must be task-2")
            if task1_band is not None and task2_band is not None:
                raw = (task1_band + Decimal("2") * task2_band) / Decimal("3")
                rounded = round_to_half_band(raw)
                writing_band = require_object(root.get("writing_band"), "result.writing_band", errors)
                if writing_band is not None:
                    try:
                        recorded_raw = Decimal(str(writing_band.get("raw_weighted_average")))
                    except (InvalidOperation, ValueError):
                        errors.append("result.writing_band.raw_weighted_average is invalid")
                    else:
                        if abs(recorded_raw - raw) > Decimal("0.001"):
                            errors.append(f"result.writing_band.raw_weighted_average must equal {raw}")
                    recorded = as_decimal_band(
                        writing_band.get("rounded"), "result.writing_band.rounded", errors
                    )
                    if recorded is not None and recorded != rounded:
                        errors.append(f"result.writing_band.rounded must equal {rounded}")
    else:
        errors.append("result.result_type must be 'single-task' or 'full-writing'")

    return {"valid": not errors, "errors": errors, "resolved_spans": resolved}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate structured IELTS score JSON and exact evidence spans."
    )
    parser.add_argument("--result", required=True, help="score result JSON")
    parser.add_argument("--response", help="single-task UTF-8 response")
    parser.add_argument("--task1-response", help="full-Writing Task 1 UTF-8 response")
    parser.add_argument("--task2-response", help="full-Writing Task 2 UTF-8 response")
    parser.add_argument("--pretty", action="store_true")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        payload = read_json(Path(args.result))
        responses: dict[str, str] = {}
        if args.response:
            responses["response"] = read_response(Path(args.response))
        if args.task1_response:
            responses["task1"] = read_response(Path(args.task1_response))
        if args.task2_response:
            responses["task2"] = read_response(Path(args.task2_response))
    except InputError as exc:
        print(json.dumps({"valid": False, "input_error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2

    result = validate_result(payload, responses)
    print(json.dumps(result, ensure_ascii=False, indent=2 if args.pretty else None, sort_keys=True))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
