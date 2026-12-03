# Findings

Seed `2026`, `64` verified tasks (`20` faithful/trap twin pairs + `24` singles). All metrics below are generated directly from `output/validation/*.json`.

## Model & Baseline Summary

| Reader / Model | Tasks Evaluated | Overall | Faithful Twins | Trap Twins | Trap Susceptibility Index |
|---|---:|---:|---:|---:|---:|
| `pixel-calibrated` | 64 | 100.0% | 100.0% | 100.0% | 0.000 |
| `pixel-naive` | 64 | 79.7% | 100.0% | 35.0% | 0.650 |
| `ollama:qwen3.5:0.8b` | 16 | 56.2% | 60.0% | 40.0% | 0.200 |
| `ollama:qwen3.5:2b` | 16 | 81.2% | 100.0% | 60.0% | 0.400 |

## Breakdown by Chart Type, Question Type, and Trap

### By Chart Type

| Category | `pixel-calibrated` | `pixel-naive` | `ollama:qwen3.5:0.8b` | `ollama:qwen3.5:2b` |
|---|---:|---:|---:|---:|
| `bar` | 100.0% | 72.7% | 0.0% | 66.7% |
| `dual` | 100.0% | 81.8% | 0.0% | 100.0% |
| `grouped` | 100.0% | 72.7% | 100.0% | 100.0% |
| `line` | 100.0% | 73.7% | 80.0% | 80.0% |
| `pie` | 100.0% | 100.0% | 50.0% | 50.0% |
| `stacked` | 100.0% | 100.0% | 100.0% | 100.0% |

### By Question Type

| Category | `pixel-calibrated` | `pixel-naive` | `ollama:qwen3.5:0.8b` | `ollama:qwen3.5:2b` |
|---|---:|---:|---:|---:|
| `argmax` | 100.0% | 60.0% | - | - |
| `argmax_total` | 100.0% | 100.0% | 100.0% | 100.0% |
| `argmin` | 100.0% | 100.0% | - | - |
| `cat_total` | 100.0% | 100.0% | - | - |
| `diff` | 100.0% | 81.0% | 0.0% | 100.0% |
| `kth` | 100.0% | 100.0% | 50.0% | 100.0% |
| `largest_increase` | 100.0% | 100.0% | 100.0% | 100.0% |
| `lookup` | 100.0% | 66.7% | 66.7% | 77.8% |
| `ratio` | 100.0% | 81.8% | 0.0% | 0.0% |
| `share` | 100.0% | 100.0% | - | - |

### By Visual Trap

| Category | `pixel-calibrated` | `pixel-naive` | `ollama:qwen3.5:0.8b` | `ollama:qwen3.5:2b` |
|---|---:|---:|---:|---:|
| `dual_axis_truncated` | 100.0% | 50.0% | 0.0% | 100.0% |
| `inverted_axis` | 100.0% | 0.0% | 0.0% | 0.0% |
| `none` | 100.0% | 100.0% | 63.6% | 90.9% |
| `truncated_axis` | 100.0% | 41.7% | 66.7% | 66.7% |

## Key Analytical Takeaways

- **Image decidability ceiling (`pixel-calibrated`):** `100.0%` across all 64 tasks (max pixel round-trip error `1.09 px`, below the 2.0 px / 1.0 pp threshold).
- **Zero-baseline trap vulnerability (`pixel-naive`):** drops from `100.0%` on faithful twins to `35.0%` on trap twins (Trap Susceptibility Index `0.650`).
- **Trap hierarchy:** `inverted_axis` (`0.0%` for naive) breaks both ranking and magnitude questions; `truncated_axis` and `dual_axis_truncated` break lookup/ratio/diff while leaving pure ranking (`argmax`, `kth`) intact.
- **Vision AI (`ollama:qwen3.5:0.8b`):** `56.2%` overall on `n=16` tasks (Faithful `60.0%` vs Trap `40.0%`, TSI `0.200`).
- **Vision AI (`ollama:qwen3.5:2b`):** `81.2%` overall on `n=16` tasks (Faithful `100.0%` vs Trap `60.0%`, TSI `0.400`).

## Validation Evidence

- Rejected and regenerated during build: `14` (logged with reasons in `output/validation/rejects.log`).
- Max pixel round-trip error across final tasks: `1.09` (tolerance 2.0 px; 1.0 pp for pies).
- Mutation testing: `64/64` wrong-answer mutants and `64/64` wrong-data mutants killed (`100%`).
- Same-seed repeatability: `True` (SHA-256 `f842417775e15419...`).
