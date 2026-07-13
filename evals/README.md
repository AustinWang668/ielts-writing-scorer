# Calibration evaluation

This directory measures estimated task bands against officially published IELTS sample bands without redistributing the prompts, candidate responses, or examiner comments.

## Sources

`official-sources.json` indexes 23 publicly available samples:

- 12 Academic samples from the 2023 IELTS Academic Writing sample pack.
- 11 General Training samples from the 2023 IELTS General Training Writing sample pack.

Each entry records the task code, script label, published overall band, source URL, and one-based PDF page numbers. Re-check the source pack before using a case if IELTS publishes a replacement.

## Prepare local cases

1. Open the source PDF listed in `official-sources.json`.
2. Use the recorded pages to locate the prompt, visual when applicable, candidate response, and examiner comment.
3. Supply that material directly to the Skill. Do not reveal the published band until after the Skill has produced its estimate.
4. Save a faithful local transcription of the candidate response outside version control.
5. Record the estimate and exact evidence quotations in a predictions file using `predictions.example.json` as the shape.

The repository intentionally does not contain the official response text. Do not commit local transcriptions unless you have permission to redistribute them.

## Calculate metrics

```bash
python3 scripts/eval_results.py \
  --manifest evals/official-sources.json \
  --predictions /path/to/predictions.json \
  --pretty
```

The report includes:

- mean absolute error in bands;
- exact-match rate;
- rate within 0.5 band;
- results split by test type and task;
- missing cases;
- exact evidence-quote verification when `response_file` is supplied.

Use strict acceptance gates for a complete release check:

```bash
python3 scripts/eval_results.py \
  --predictions /path/to/predictions.json \
  --require-complete \
  --require-evidence-files \
  --minimum-within-half 0.75 \
  --pretty
```

The command exits with status 1 when a requested acceptance gate fails and status 2 when an input file is invalid.

## Interpretation

Treat the published band as a useful calibration target, not a definitive criterion-level label. The official packs provide an overall task band and examiner commentary, but not four separate criterion scores for every script. Report the model, date, prompt version, and complete result set whenever publishing metrics.
