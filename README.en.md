# IELTS Writing Scorer

English | [简体中文](README.md)

A Codex skill for strict, evidence-linked IELTS Writing assessment, inline annotation, personalised practice, and guided rewriting. It supports Academic and General Training Task 1, Task 2, and weighted full-Writing estimates using the official public IELTS criteria.

> Scores are unofficial AI estimates and do not replace results from a certified IELTS examiner.

## Features

- Scores all four public criteria separately.
- Covers Academic Task 1, General Training Task 1, and Task 2.
- Links feedback to exact excerpts from the submitted response.
- Marks high-impact original spans with labels such as `[G1]`, `[L1]`, `[CC1]`, and `[TR1]`.
- Builds measurable next-response goals, targeted micro-exercises, and a submission checklist from observed problems.
- Checks word count and handles missing prompts, missing visuals, and unclear handwriting conservatively.
- Calculates task bands and a full-Writing estimate with Task 2 weighted twice.
- Optionally creates a complete target-band example with paragraph guidance, criterion-level improvements, and reusable lessons.
- Includes a source-only calibration manifest for 23 official samples and a deterministic metrics script.
- Can return Schema-defined structured JSON with checks for word count, score arithmetic, source hash, and exact evidence matches.
- Does not call an external scoring API; its helper scripts work offline with no third-party Python dependency.

## Requirements

- Codex desktop app, Codex CLI, or the Codex IDE extension.
- Python 3.10 or later for the deterministic helper scripts.
- Git for manual installation and updates.

See OpenAI's [Build skills documentation](https://learn.chatgpt.com/docs/build-skills) for the current skill format, discovery locations, and invocation behavior.

## Install

### Ask Codex to install it

```text
$skill-installer Install the skill from https://github.com/AustinWang668/ielts-writing-scorer
```

### Install manually

The current user-level skill directory documented by Codex is `$HOME/.agents/skills`:

```bash
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/AustinWang668/ielts-writing-scorer.git \
  "$HOME/.agents/skills/ielts-writing-scorer"
```

Codex normally detects the new skill automatically. Restart Codex if it does not appear.

To update:

```bash
git -C "$HOME/.agents/skills/ielts-writing-scorer" pull --ff-only
```

## Use

Invoke it explicitly:

```text
$ielts-writing-scorer Score this IELTS Task 2 response and explain the result in English.
```

Or use a natural-language request that matches the skill:

```text
Assess this Academic Task 1 report and identify the three biggest barriers to a higher band.
```

Recommended input:

```text
Test type: Academic / General Training
Task: Task 1 / Task 2
Feedback language: English (optional)
Target band: 7.5 (optional, for rewriting)

Full prompt or visual:
[Paste the prompt; attach the chart, map, plan, or process for Academic Task 1]

Candidate response:
[Paste the complete response]
```

For a score followed by an example rewrite:

```text
$ielts-writing-scorer Score this response strictly, then rewrite it at approximately Band 7.5 and explain the improvements.
```

To prevent rewriting:

```text
$ielts-writing-scorer Score only. Do not rewrite the response.
```

For inline annotation and targeted practice:

```text
$ielts-writing-scorer Score this response, annotate the highest-impact issues in the original, and create two targeted exercises plus a checklist for my next response.
```

The default output marks three to eight high-impact spans without duplicating the entire essay. Ask for “complete-response markup” when you want every relevant sentence reviewed. Markers are inserted into an exact copy; the evidence text is not silently corrected.

## Required inputs

| Task | Required material | Minimum words |
| --- | --- | ---: |
| Academic Task 1 | Complete chart, table, map, plan, process, or diagram plus the candidate response | 150 |
| General Training Task 1 | Complete letter prompt and bullet points plus the candidate response | 150 |
| Task 2 | Complete prompt plus the candidate response | 250 |

If essential source material is missing, the skill reports only criteria that can be judged reliably. It does not invent a Task Achievement/Response score or an overall task band. An underlength response is judged through the public criteria; no fabricated fixed penalty is applied.

## Default output

1. Unofficial estimate, plausible range, and machine-estimated word count.
2. Four-criterion scorecard with band reasoning and source-text evidence.
3. The three highest-impact improvement priorities.
4. Exact-match inline annotations covering language, cohesion, and locally observable task issues.
5. Three measurable goals, two micro-exercises, and a short submission checklist.
6. After consent, a target-band example, paragraph guidance, criterion-level comparison, and rewrite summary.

The full-Writing estimate uses:

```text
(Task 1 + 2 × Task 2) ÷ 3
```

## Helper scripts

The scripts use only the Python standard library. Set an absolute skill path so the commands work from any current directory:

```bash
SKILL_DIR="$HOME/.agents/skills/ielts-writing-scorer"
python3 "$SKILL_DIR/scripts/text_stats.py" --task task-2 --input "/absolute/path/to/essay.txt" --pretty
python3 "$SKILL_DIR/scripts/band_score.py" task 7 7.5 7 6.5 --pretty
python3 "$SKILL_DIR/scripts/band_score.py" writing --task1 6.5 --task2 7.0 --pretty
```

Valid task values for `text_stats.py` are `academic-1`, `general-1`, and `task-2`. Band inputs must be between 0 and 9 in whole- or half-band increments.

### Structured score JSON

When asked for JSON, machine-readable output, batch processing, or an audit artifact, the skill returns a result conforming to [`schemas/score-result.schema.json`](schemas/score-result.schema.json). A single response uses `single-task`; a complete pair uses `full-writing`. Evidence is stored as an exact quote plus its occurrence number, and each task includes the SHA-256 of the exact response.

```bash
python3 "$SKILL_DIR/scripts/validate_score_json.py" \
  --result "/absolute/path/to/result.json" \
  --response "/absolute/path/to/essay.txt" \
  --pretty
```

For a complete pair, use `--task1-response` and `--task2-response`. The validator recomputes word count, task averages, weighted Writing bands, and exact evidence matches. Exit codes are `0` for valid, `1` for a validation failure, and `2` for an input-file error.

### Official-sample calibration

[`evals/official-sources.json`](evals/official-sources.json) indexes the source, pages, and published band for 23 official public samples without redistributing the full prompts, responses, or examiner comments.

```bash
python3 "$SKILL_DIR/scripts/eval_results.py" \
  --predictions /path/to/predictions.json \
  --require-complete \
  --require-evidence-files \
  --minimum-within-half 0.75 \
  --pretty
```

See [`evals/README.md`](evals/README.md) for the blind-scoring procedure and prediction format. The report includes mean absolute error, exact rate, within-0.5 rate, task splits, missing cases, and exact evidence-match status.

## Sources and limitations

The operational references in [`references/`](references/) paraphrase public criteria from:

- [IELTS Writing preparation and marking overview](https://ielts.org/take-a-test/preparation-resources/writing-test-resources)
- [IELTS Academic Writing format](https://ielts.org/take-a-test/test-types/ielts-academic-test/ielts-academic-format-writing)
- [British Council Writing Band Descriptors](https://takeielts.britishcouncil.org/sites/default/files/ielts_writing_band_descriptors.pdf)

The project is not affiliated with or endorsed by IELTS, the British Council, IDP, or Cambridge University Press & Assessment. It does not fabricate unseen Academic Task 1 data, accuse a candidate of plagiarism without external evidence, or guarantee that a target-band example will receive that band in a live examination.

## Privacy and security

Scoring does not require a candidate name, candidate number, school, email address, or contact details. Crop or redact them from photographed responses. Do not commit real candidate writing, generated score JSON, or local prediction files to this public repository. The helper scripts run locally and do not send responses to an external scoring API. Report security issues through GitHub private vulnerability reporting; see [`SECURITY.md`](SECURITY.md).

## Contributing

Issues and pull requests are welcome. Changes to scoring guidance should cite official public IELTS material. Script changes should cover valid inputs, invalid bands, and rounding boundaries, and must preserve the distinction between an AI estimate and an official score.

## License

[MIT License](LICENSE)
