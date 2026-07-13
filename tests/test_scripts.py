from __future__ import annotations

import argparse
import sys
import unittest
from decimal import Decimal
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import band_score  # noqa: E402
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


if __name__ == "__main__":
    unittest.main()
