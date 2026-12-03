# Findings

Seed 2026, 64 tasks (20 faithful/trap twin pairs + singles). All numbers come from `output/validation/*.json`.

**Scope note:** no commercial vision model was run in the build environment (no API key available). The rows below are two deterministic non-AI readers. Real model results can be added with `python run.py --models anthropic:<model-id>` (harness included, untested here).

| Reader | Overall | Faithful twins | Trap twins | Trap Susceptibility Index |
|---|---|---|---|---|
| pixel-calibrated | 98.4% | 100.0% | 100.0% | 0.00 |
| pixel-naive | 78.1% | 100.0% | 35.0% | 0.65 |

## What the data says

- `pixel-calibrated` (reads axes correctly) is the ceiling: 98.4%, so the images themselves decide the answers. Its single miss (S001) is an exact sum on a labeled bar chart where one bar is off by 1 px; a reader of the printed labels would be exact, so the 0-tolerance task was kept.
- `pixel-naive` assumes bars/lines start at zero. It stays at 100.0% on faithful twins but falls to 35.0% on trap twins: the trap, not the question, causes the failure (Trap Susceptibility Index 0.65).
- By question type for the naive reader: argmax 100%, argmax_total 100%, cat_total 100%, diff 83%, kth 100%, lookup 67%, ratio 78%, total 0%. Ranking questions (argmax, kth) survive a truncated axis; magnitude questions (lookup, diff, ratio) break.
- By trap: dual_axis_truncated 0%, none 98%, truncated_axis 47%. The dual-axis trap is the most damaging.

## Validation evidence

- Rejected and regenerated during generation: 10 (reasons in `output/validation/rejects.log`, mostly pixel round-trip failures such as markers hidden behind bars).
- Max pixel round-trip error across final tasks: 1.41 (tolerance 2 px; 1 pp for pies).
- Mutation testing: 64/64 wrong-answer mutants and 64/64 wrong-data mutants rejected.
- Re-run with the same seed is byte-identical: True (digest `f63591027f0b8e14...`).
