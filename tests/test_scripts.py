from __future__ import annotations

import argparse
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
