from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import band_score  # noqa: E402
import eval_results  # noqa: E402
import text_stats  # noqa: E402
import validate_score_json  # noqa: E402


class BandScoreTests(unittest.TestCase):
    def test_quarter_rounds_to_half(self) -> None:
        self.assertEqual(band_score.round_to_half_band(Decimal("6.25")), Decimal("6.5"))

    def test_three_quarters_rounds_up(self) -> None:
        self.assertEqual(band_score.round_to_half_band(Decimal("6.75")), Decimal("7"))

    def test_below_quarter_rounds_down(self) -> None:
        self.assertEqual(band_score.round_to_half_band(Decimal("6.24")), Decimal("6"))

    def test_task_average(self) -> None:
        result = band_score.task_result(
            [Decimal("7"), Decimal("7.5"), Decimal("7"), Decimal("6.5")]
        )
        self.assertEqual(result["raw_average"], "7.000")
        self.assertEqual(result["rounded_task_band"], "7.0")

    def test_weighted_writing_score(self) -> None:
        result = band_score.writing_result(Decimal("6.5"), Decimal("7"))
        self.assertEqual(result["raw_weighted_average"], "6.833")
        self.assertEqual(result["rounded_writing_band"], "7.0")

    def test_invalid_half_step_is_rejected(self) -> None:
        with self.assertRaises(argparse.ArgumentTypeError):
            band_score.parse_band("6.25")

    def test_out_of_range_band_is_rejected(self) -> None:
        with self.assertRaises(argparse.ArgumentTypeError):
            band_score.parse_band("9.5")


class TextStatsTests(unittest.TestCase):
    def test_counts_words_paragraphs_and_sentences(self) -> None:
        result = text_stats.analyze(
            "First paragraph has one sentence.\n\nSecond paragraph has another.",
            "academic-1",
        )
        self.assertEqual(result["word_count_estimate"], 9)
        self.assertEqual(result["paragraph_count"], 2)
        self.assertEqual(result["sentence_count_estimate"], 2)
        self.assertFalse(result["meets_minimum"])

    def test_hyphenated_word_and_contraction_are_single_tokens(self) -> None:
        result = text_stats.analyze("It's a well-designed chart.", "academic-1")
        self.assertEqual(result["word_count_estimate"], 4)

    def test_empty_response(self) -> None:
        result = text_stats.analyze("", "task-2")
        self.assertEqual(result["word_count_estimate"], 0)
        self.assertIn("No countable English words were found.", result["warnings"])


class StructuredScoreTests(unittest.TestCase):
    response = "Public transport reduces traffic and makes cities easier to live in."

    def task(self, task_type: str = "task-2", scores: tuple[float, ...] = (6.5, 6.5, 6.0, 6.0)) -> dict[str, object]:
        stats = text_stats.analyze(self.response, task_type)
        criterion_names = validate_score_json.CRITERIA
        criteria = {}
        for name, score in zip(criterion_names, scores):
            criteria[name] = {
                "score": score,
                "band_boundary": "Between the adjacent public descriptors.",
                "rationale": "A concise evidence-linked rationale.",
                "evidence": [{"quote": "Public transport", "occurrence": 1}],
            }
        raw = sum(Decimal(str(score)) for score in scores) / Decimal("4")
        rounded = band_score.round_to_half_band(raw)
        return {
            "task_type": task_type,
            "response_sha256": hashlib.sha256(self.response.encode("utf-8")).hexdigest(),
            "word_count": {
                "estimate": stats["word_count_estimate"],
                "minimum": stats["minimum_words"],
                "meets_minimum": stats["meets_minimum"],
            },
            "completeness": {
                "prompt_supplied": True,
                "source_visual_supplied": None,
                "task_score_rateable": True,
                "notes": [],
            },
            "criteria": criteria,
            "task_band": {"raw_average": float(raw), "rounded": float(rounded)},
            "confidence_range": {
                "lower": float(max(Decimal("0"), rounded - Decimal("0.5"))),
                "upper": float(min(Decimal("9"), rounded + Decimal("0.5"))),
            },
            "priorities": ["Develop each main idea more fully."],
            "annotations": [
                {
                    "id": "L1",
                    "category": "lexical",
                    "quote": "makes cities easier to live in",
                    "occurrence": 1,
                    "suggestion": "makes cities more liveable",
                    "reason": "Use a concise, natural collocation.",
                }
            ],
            "training": None,
        }

    def result(self) -> dict[str, object]:
        return {
            "schema_version": "1.0",
            "skill_version": "0.3.0",
            "result_type": "single-task",
            "test_type": "academic",
            "task": self.task(),
            "disclaimer": "Unofficial AI estimate.",
        }

    def test_valid_single_task_result(self) -> None:
        result = validate_score_json.validate_result(self.result(), {"response": self.response})
        self.assertTrue(result["valid"], result["errors"])
        self.assertGreaterEqual(len(result["resolved_spans"]), 5)

    def test_changed_response_fails_hash_and_evidence(self) -> None:
        result = validate_score_json.validate_result(
            self.result(), {"response": "This response was replaced."}
        )
        self.assertFalse(result["valid"])
        self.assertTrue(any("sha256" in error for error in result["errors"]))
        self.assertTrue(any("exactly match" in error for error in result["errors"]))

    def test_wrong_band_arithmetic_fails(self) -> None:
        payload = self.result()
        payload["task"]["task_band"]["rounded"] = 7.0  # type: ignore[index]
        result = validate_score_json.validate_result(payload, {"response": self.response})
        self.assertFalse(result["valid"])
        self.assertTrue(any("rounded must equal" in error for error in result["errors"]))

    def test_schema_is_valid_json_with_expected_identity(self) -> None:
        schema = json.loads((ROOT / "schemas" / "score-result.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
        self.assertIn("singleResult", schema["$defs"])

    def test_full_writing_weight_is_validated(self) -> None:
        task1 = self.task("academic-1", (6.0, 6.0, 6.0, 6.0))
        task2 = self.task("task-2", (7.0, 7.0, 7.0, 7.0))
        payload = {
            "schema_version": "1.0",
            "skill_version": "0.3.0",
            "result_type": "full-writing",
            "test_type": "academic",
            "task1": task1,
            "task2": task2,
            "writing_band": {"raw_weighted_average": 6.667, "rounded": 6.5},
            "disclaimer": "Unofficial AI estimate.",
        }
        result = validate_score_json.validate_result(
            payload, {"task1": self.response, "task2": self.response}
        )
        self.assertTrue(result["valid"], result["errors"])

    def test_scripts_run_from_unrelated_directory(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            response_path = root / "response.txt"
            result_path = root / "result.json"
            response_path.write_text(self.response, encoding="utf-8")
            result_path.write_text(json.dumps(self.result()), encoding="utf-8")
            commands = [
                [sys.executable, str(ROOT / "scripts" / "text_stats.py"), "--task", "task-2", "--input", str(response_path)],
                [sys.executable, str(ROOT / "scripts" / "band_score.py"), "task", "6.5", "6.5", "6", "6"],
                [sys.executable, str(ROOT / "scripts" / "validate_score_json.py"), "--result", str(result_path), "--response", str(response_path)],
            ]
            for command in commands:
                completed = subprocess.run(command, cwd=root, check=False, capture_output=True, text=True)
                self.assertEqual(completed.returncode, 0, completed.stderr or completed.stdout)


class EvaluationTests(unittest.TestCase):
    def manifest(self) -> dict[str, object]:
        return {
            "cases": [
                {
                    "id": "case-a",
                    "test_type": "academic",
                    "task": "task-1",
                    "official_band": 5.0,
                },
                {
                    "id": "case-b",
                    "test_type": "academic",
                    "task": "task-2",
                    "official_band": 7.0,
                },
            ]
        }

    def test_metrics_and_exact_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "response.txt").write_text("An exact original excerpt.", encoding="utf-8")
            predictions = {
                "predictions": [
                    {
                        "case_id": "case-a",
                        "estimated_band": 5.5,
                        "response_file": "response.txt",
                        "evidence_quotes": ["exact original"],
                    },
                    {
                        "case_id": "case-b",
                        "estimated_band": 7.0,
                        "evidence_quotes": [],
                    },
                ]
            }
            result = eval_results.evaluate(self.manifest(), predictions, root)

        self.assertEqual(result["summary"]["mae"], 0.25)
        self.assertEqual(result["summary"]["within_0_5_rate"], 1.0)
        self.assertEqual(result["summary"]["exact_rate"], 0.5)
        self.assertEqual(result["summary"]["evidence_checks"], {"not-run": 1, "passed": 1})

    def test_unknown_case_is_rejected(self) -> None:
        predictions = {
            "predictions": [
                {"case_id": "missing", "estimated_band": 6.0, "evidence_quotes": []}
            ]
        }
        with self.assertRaises(eval_results.EvaluationError):
            eval_results.evaluate(self.manifest(), predictions, Path("."))

    def test_invalid_estimate_step_is_rejected(self) -> None:
        predictions = {
            "predictions": [
                {"case_id": "case-a", "estimated_band": 6.25, "evidence_quotes": []}
            ]
        }
        with self.assertRaises(eval_results.EvaluationError):
            eval_results.evaluate(self.manifest(), predictions, Path("."))

    def test_official_manifest_has_23_unique_cases(self) -> None:
        payload = json.loads((ROOT / "evals" / "official-sources.json").read_text(encoding="utf-8"))
        indexed = eval_results.index_manifest(payload)
        self.assertEqual(len(indexed), 23)
        self.assertEqual(len(set(indexed)), 23)

    def test_minimum_rate_gate_fails_without_predictions(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest_path = root / "manifest.json"
            predictions_path = root / "predictions.json"
            manifest_path.write_text(json.dumps(self.manifest()), encoding="utf-8")
            predictions_path.write_text('{"predictions": []}', encoding="utf-8")
            completed = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts" / "eval_results.py"),
                    "--manifest",
                    str(manifest_path),
                    "--predictions",
                    str(predictions_path),
                    "--minimum-within-half",
                    "0.75",
                ],
                check=False,
                capture_output=True,
                text=True,
            )
        self.assertEqual(completed.returncode, 1)


if __name__ == "__main__":
    unittest.main()
