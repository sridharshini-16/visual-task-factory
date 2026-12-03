# Visual Task Factory (Track 2): ChartTrap Twins

Synthetic chart question-answering tasks where **every answer is computed from seeded data and independently verified from the image's pixels, with no AI judge**.

**Practical problem:** Real-world dashboards and reports routinely use truncated Y-axes, mismatched dual axes, and inverted scales. Both humans and vision AI models misread magnitudes from them while still scoring well on standard clean charts.

## Unique Feature: Twin Trap Pairs + Pixel Round-Trip Proof
- **Twin Trap Pairs:** Each pair renders the exact same seeded data and exact same question twice — once faithfully (zero-based standard axis) and once with a calibrated visual trap (`truncated_axis`, `dual_axis_truncated`, or `inverted_axis`). The accuracy gap (`faithful_acc - trap_acc`) defines the **Trap Susceptibility Index (TSI)**.
- **AI-Free Pixel Round-Trip Verification:** Every image is verified by recovering the chart values directly from its PNG pixels (`<= 2.0 px`, or `<= 1.0 pp` for pies), confirming non-overlapping labels, recomputing the answer in pure Python, and proving the image alone decides the ground-truth answer.

## Quickstart (One Command)
```bash
pip install -r requirements.txt
python run.py
```
Docker:
```bash
docker build -t vtf .
docker run --rm -v ${PWD}/output:/app/output vtf
```
Defaults: `--seed 2026 --pairs 20 --singles 24` (`64` tasks). Exit code is non-zero if determinism or mutation testing fails.

## UI Combo (Vibrant Indigo-Teal Palette)
Both UIs share a clean, vibrant Indigo-Teal palette (`#F6F8FC` background, `#FFFFFF` cards, `#4F46E5` indigo & `#0EA5E9` cyan accents, `#0F172A` crisp dark text):
1. **Static Gallery (`output/index.html`):** Generated automatically by `run.py` with summary cards, model & breakdown tables, trap/chart filter chips, and side-by-side Twin Pair comparison cards.
2. **Interactive Gradio Explorer & Photo Analyzer (`app.py`):** Launch with `python app.py` for 5 interactive tabs:
   - *Upload & Analyze Photo* (reusable photo/chart analyzer with live loading spinner, pixel telemetry, local Ollama VLM description & trap audit displayed below the image, plus `.md` report download)
   - *Twin Trap Pairs & Task Explorer* (side-by-side inspection + distortion & pixel round-trip diagnostics)
   - *Model Findings & Validation* (full reader/VLM comparison & breakdowns)
   - *Generate & Verify Custom Dataset* (live custom-seed generation + mutation & determinism checks)
   - *Try-It-Yourself Quiz* (interactive chart QA challenge against `pixel-calibrated` and `pixel-naive`)

## What Is Generated
- **Charts (6):** `bar`, `grouped`, `stacked`, `line`, `dual` (bar + line), `pie` (labeled exact & unlabeled tolerance variants).
- **Question Types (11):** `lookup`, `argmax`, `argmin`, `kth`, `diff`, `ratio`, `total`, `largest_increase`, `cat_total`, `argmax_total`, `share`.
- **Visual Traps (3):** `truncated_axis`, `dual_axis_truncated`, `inverted_axis`.
- Zero external network access or credentials are needed for generation, verification, or testing.

## Validation Evidence (`output/validation/` & `FINDINGS.md`)
From seed `2026` (`64` tasks, `20` twin pairs + `24` singles):
- **Schema + Pure-Python Recomputation + Decidability:** `64/64` pass (`pixel-calibrated` ceiling = `100.0%`).
- **Max Pixel Round-Trip Error:** `1.09 px` (limit: `2.0 px`, `1.0 pp` for pies).
- **Auto-Rejected & Regenerated:** `14` items rejected during generation (e.g., occluded line markers, rounding edge cases) and logged in `output/validation/rejects.log`.
- **Mutation Testing:** `64/64` wrong-answer mutants + `64/64` wrong-data mutants killed (`100%` kill rate).
- **Same-Seed Repeatability:** `True` (byte-identical SHA-256 `f842417775e15419...`).

## Model Evaluation Findings (`--models`)
Evaluated deterministic baselines (`n=64`) and two local Ollama vision-language models on a balanced fixed 16-task subset (`n=16` covering all 6 chart types and all 3 traps):

| Reader / Model | Tasks | Overall | Faithful Twins | Trap Twins | Trap Susceptibility Index |
|---|---:|---:|---:|---:|---:|
| `pixel-calibrated` | 64 | 100.0% | 100.0% | 100.0% | 0.000 |
| `pixel-naive` | 64 | 79.7% | 100.0% | 35.0% | 0.650 |
| `ollama:qwen3.5:0.8b` | 16 | 56.2% | 60.0% | 40.0% | 0.200 |
| `ollama:qwen3.5:2b` | 16 | 81.2% | 100.0% | 60.0% | 0.400 |

See `FINDINGS.md` for full breakdowns by chart type, question type, and visual trap. Re-run with local or API models:
```bash
python run.py --models ollama:qwen3.5:0.8b ollama:qwen3.5:2b --eval-limit 16
```

## Automated Tests
```bash
pytest -v
```
All 8 tests in `tests/test_pipeline.py` cover determinism, 100% calibrated decidability, inverted-axis traps, 100% mutation kill rate, response parsing, HTML UI rendering, Light/Dark theme support, and photo analyzer telemetry.

## Repository Layout
- `run.py` — End-to-end CLI pipeline, verification, determinism check, evaluation, and HTML report builder.
- `app.py` — Interactive Gradio 6 web app (Vibrant Indigo-Teal UI combo with Light default + Dark theme toggle, collapsible sample charts, and reusable Photo Analyzer).
- `vtf/analyzer.py` — Reusable image/chart visual analyzer (pixel telemetry + local Ollama VLM report & `.md` export).
- `vtf/gen.py` — Seeded chart spec builder and deterministic Matplotlib renderer.
- `vtf/verify.py` — AI-free schema, label-overlap, pure-Python recomputation, pixel round-trip, and mutation verifier.
- `vtf/pipeline.py` — Twin pair & single task assembly with rejection logging and distortion metrics.
- `vtf/evaluate.py` — Deterministic baselines (`pixel-calibrated`, `pixel-naive`) and VLM providers (`ollama`, `anthropic`, `openai`).
- `vtf/report.py` — Self-contained static Vibrant Indigo-Teal HTML gallery (`output/index.html`) with Dark/Light toggle.
- `make_findings.py` — Regenerates `FINDINGS.md` directly from `output/validation/*.json`.
- `make_deck.py` — Generates `docs/Visual_Task_Factory_Deck.pdf` (`< 5 MB`).
- `TECHNICAL.md`, `FINDINGS.md`, `WALKTHROUGH.md`, `SUBMISSION.md`, `tests/test_pipeline.py`.
