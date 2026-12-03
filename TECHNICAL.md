# Technical Explanation — Visual Task Factory: ChartTrap Twins

## 1. Practical Problem & Motivation
Real-world dashboards, earnings decks, and analytics reports routinely distort visual perception through **truncated Y-axes**, **mismatched dual axes**, and **inverted Y-axes**. Even when raw numeric values are identical, visual traps cause both humans and vision-language models (VLMs) to misread magnitudes, overestimate ratios, or invert rankings. **ChartTrap Twins** measures this exact vulnerability without relying on any AI judge.

## 2. Tools & Models Declared
- **Core Pipeline (100% AI-free):** Python 3.12, `numpy==2.5.4`, `matplotlib==3.11.2` (Agg backend), `pillow==13.0.0`, `pytest>=9.0.0`.
- **Interactive UI Combo:** Self-contained static HTML/CSS/JS gallery (`output/index.html`) + interactive `gradio>=6.0.0` app (`app.py`), unified under a light nude shade palette (`#FDF8F5`, `#F5E9E2`, `#EEDAD0`, `#DFC7BA`, `#B88E7D`, dark text `#2B211E`).
- **Evaluated Vision Models (Evaluation Harness Only):** Local Ollama VLMs (`ollama:qwen3.5:0.8b` and `ollama:qwen3.5:2b`). Neither model is ever used in task generation, ground-truth computation, or verification. Optional API providers (`anthropic:<model>`, `openai:<model>`) are supported via `--models`.
- **Network & Credentials:** Zero external network calls or credentials are required to generate, verify, or test tasks.

## 3. Pipeline Architecture & Design Decisions
`seeded spec (random.Random) -> deterministic matplotlib render -> independent pure-Python solve() -> pixel round-trip verification -> mutation testing -> repeatability check -> tasks.jsonl + UI`

1. **Task Variation:**
   - **5 Domain Themes:** Clinic visits (patients), Monthly electricity use (kWh vs Peak load %), Warehouse shipments (crates vs Delay rate %), Rainfall (mm vs Humidity %), Store sales (units vs Return rate %).
   - **6 Chart Types:** `bar`, `grouped`, `stacked`, `line`, `dual` (bar + line), and `pie` — in both `labeled` (exact tolerance) and `unlabeled` (calibrated visual tolerance) variants.
   - **11 Question Types:** `lookup`, `argmax`, `argmin`, `kth`, `diff`, `ratio`, `total`, `largest_increase`, `cat_total`, `argmax_total`, and `share`.
   - **3 Deliberate Visual Traps (Twin Pairs):**
     - `truncated_axis`: Y-axis starts above zero (`lo - step`) on bar, grouped, and line charts.
     - `dual_axis_truncated`: Right-hand secondary axis is truncated independently of the left axis.
     - `inverted_axis`: Y-axis runs top-to-bottom (`0` at top, `ymax` at bottom) on line charts.
2. **Sub-Unit Pixel Resolution (`1 px <= 1 data unit`):**
   - Plot canvas is `800x540` at `100 DPI` (`362 px` plot height) and series ranges stay `<= 340` units, guaranteeing `< 1.0` data unit per pixel so integer values on labeled and unlabeled charts are geometrically unambiguous.
   - Anti-aliasing is disabled on data marks (`antialiased=False`, `linewidth=0`) and PNG metadata is stripped (`metadata={"Software": None}`) for byte-identical determinism across runs.

## 4. Independent AI-Free Verification Gates
1. **Schema Check:** Validates all required fields, types, and non-negative tolerances.
2. **Label Collision Check:** Verifies via Matplotlib window extents that printed bar/pie labels never overlap (`text_overlap == False`).
3. **Pure-Python Answer Recomputation:** `verify.solve()` independently re-derives every answer from `spec` without calling `gen.py`.
4. **Pixel Round-Trip Proof (`<= 2.0 px` / `1.0 pp`):** `verify.extract()` recovers every data point solely from rendered PNG pixel rows/columns (using unbiased sub-pixel edge calibration `r0 + 0.5` for bar tops, marker midpoint for lines, run length for stacked segments, and exact RGB wedge pixel share for pies) and verifies the recovered values match `spec` and independently decide the ground-truth answer. Any failed task (e.g., a line marker occluded behind a bar) is rejected, logged to `output/validation/rejects.log`, and regenerated.
5. **Mutation Testing:** Every task generates one wrong-answer mutant (must fail `recompute`) and one wrong-data mutant against the unchanged image (must fail `pixel_check`), requiring a `100%` kill rate.
6. **Byte-Identical Repeatability:** The full pipeline runs twice with the same seed into separate directories and asserts identical SHA-256 digests over all PNGs and `tasks.jsonl`.

## 5. Assumptions & Limits
- Unlabeled numeric tolerances reflect human visual reading resolution (`3%` of axis top for lookup, `5%` for diff, `12%` relative for ratio, `2.0 pp` for unlabeled pie shares).
- `verify.extract()` uses axis pixel bounds recorded at render time (`calib`) rather than OCR on tick labels; it is completely independent of the true data and answers, though coupled to the renderer's coordinate frame.
- Local VLM evaluation (`--eval-limit 16`) was benchmarked on a balanced fixed subset covering all 6 chart types and all 3 trap types to keep CPU inference practical; full 64-task evaluation is supported via `python run.py --models ...` without `--eval-limit`.
