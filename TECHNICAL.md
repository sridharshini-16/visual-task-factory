# Technical explanation

## Tools and models declared
Python 3.12, numpy 2.5.4, matplotlib 3.11.2 (Agg backend), Pillow 13.0.0. **No AI model is used** in generation, verification or the built-in baselines. Optional: Anthropic Messages API for evaluation only, if the user supplies a key.

## Pipeline
seeded spec (theme, categories, values on a gap-enforced grid) -> matplotlib render (anti-aliasing off for data marks, fixed layout, no PNG metadata) -> question + exact answer (numpy-style logic in `gen.py`) -> verification -> `tasks.jsonl`.
Values are drawn from a 16-point grid so any two values in a series differ by at least about 6% of range, which keeps rankings visually decidable. Largest-increase and argmax-total questions are re-drawn if the answer is not unique.

## Verification (AI-free)
- **Recompute:** `verify.solve` re-derives each answer in pure Python and must equal the stored one.
- **Pixel round-trip:** `verify.extract` finds each series by exact colour at known category columns. Bars use top edge, stacked segments use run length, lines use marker centre, pies use wedge pixel share. Axis calibration comes from the render's two axis limits. Recovered data must be within 2 px (1 pp for pies) of the spec.
- **Decidability:** the answer recomputed from recovered values must match (categorical) or be within tolerance (unlabeled numeric).
- **Mutation testing:** one wrong-answer mutant and one wrong-data mutant per task must be rejected.
- **Repeatability:** the whole build runs twice into separate folders and digests must match.

## Variation and traps
5 themes (clinic visits, electricity, shipments, rainfall, store sales), 6 chart types, 11 question types, labeled/unlabeled, 2 trap types. Assumption: the trap is subtle by design (axis starts a few ticks above zero), not a cartoonish distortion.

## Assumptions and limits
Tolerances are 3-5% of axis top for unlabeled magnitudes, 12% for ratios, 2 points for shares. Calibration uses axis limits recorded at render time, so the extractor is independent of the data and answers but not of the renderer's layout.
