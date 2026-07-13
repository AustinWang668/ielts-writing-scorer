#!/usr/bin/env python3
"""Return deterministic text statistics for an IELTS Writing response."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


MINIMUM_WORDS = {
    "academic-1": 150,
    "general-1": 150,
    "task-2": 250,
}

WORD_PATTERN = re.compile(
    r"[A-Za-z]+(?:['’][A-Za-z]+)?(?:-[A-Za-z]+(?:['’][A-Za-z]+)?)*"
    r"|\d+(?:[.,:/-]\d+)*"
)
SENTENCE_END_PATTERN = re.compile(r"[.!?]+(?:[\"'”’]+)?(?=\s|$)")


def read_text(input_path: str | None) -> str:
    if input_path:
        return Path(input_path).read_text(encoding="utf-8")
    return sys.stdin.read()


def count_paragraphs(text: str) -> int:
    stripped = text.strip()
    if not stripped:
        return 0
    return len([part for part in re.split(r"\n\s*\n+", stripped) if part.strip()])


def count_sentences(text: str) -> int:
    stripped = text.strip()
    if not stripped:
        return 0
    endings = SENTENCE_END_PATTERN.findall(stripped)
    tail = SENTENCE_END_PATTERN.split(stripped)[-1].strip()
    return len(endings) + (1 if tail else 0)


def analyze(text: str, task: str) -> dict[str, object]:
    words = WORD_PATTERN.findall(text)
    minimum = MINIMUM_WORDS[task]
    word_count = len(words)
    warnings: list[str] = []

    if word_count == 0:
        warnings.append("No countable English words were found.")
    if 0 < word_count <= 20:
        warnings.append("The response contains 20 words or fewer; consult the public Band 1 limiter.")
    if word_count < minimum:
        warnings.append(
            f"The machine-estimated word count is below the {minimum}-word task minimum; "
            "do not apply an invented fixed penalty."
        )

    return {
        "task": task,
        "word_count_estimate": word_count,
        "minimum_words": minimum,
        "meets_minimum": word_count >= minimum,
        "paragraph_count": count_paragraphs(text),
        "sentence_count_estimate": count_sentences(text),
        "character_count_excluding_whitespace": len(re.sub(r"\s", "", text)),
        "warnings": warnings,
        "counting_note": (
            "Counts English words, contractions, hyphenated compounds, and numeric expressions "
            "as single tokens; official examiner conventions may differ at the margins."
        ),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Compute non-scoring text statistics for an IELTS Writing response."
    )
    parser.add_argument("--task", choices=sorted(MINIMUM_WORDS), required=True)
    parser.add_argument("--input", help="UTF-8 text file; read standard input when omitted")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        text = read_text(args.input)
    except (OSError, UnicodeError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2

    result = analyze(text, args.task)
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
