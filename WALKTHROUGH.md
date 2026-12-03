# End-to-End Walkthrough Video Script (2–3 Minutes)

Use this script to record the end-to-end walkthrough video for submission:

## 1. Problem & Unique Feature (0:00 – 0:30)
- Show `README.md` and `output/index.html` (Vibrant Indigo-Teal UI).
- Explain the practical problem: real-world charts routinely use truncated, dual-axis, or inverted Y-axes that fool both humans and vision AI models.
- Explain **ChartTrap Twins**: every Twin Pair renders identical seeded data and the exact same question twice — once faithfully, once with a calibrated visual trap — measuring the **Trap Susceptibility Index** (`faithful_acc - trap_acc`).

## 2. One-Command Pipeline & AI-Free Verification (0:30 – 1:15)
- Run in terminal:
  ```bash
  python run.py
  ```
- Highlight the terminal output:
  - `64` verified tasks (`20` twin pairs + `24` singles)
  - Auto-rejected and regenerated items logged to `output/validation/rejects.log`
  - Max pixel round-trip error `<= 2.0 px` (`1.0 pp` for pies)
  - Mutation testing: `100%` kill rate (`64/64` answer mutants + `64/64` data mutants)
  - `deterministic_rerun_identical: true` with matching SHA-256 digest
- Run automated tests:
  ```bash
  pytest -v
  ```

## 3. Interactive UI Combo Walkthrough (1:15 – 2:10)
- Open `output/index.html` in browser and filter by `twin pairs`, `truncated axis`, `dual axis truncated`, and `inverted axis`.
- Launch the Gradio companion UI:
  ```bash
  python app.py
  ```
- Walk through all 5 tabs in the Vibrant Indigo-Teal UI:
  1. **Twin Trap Pairs & Task Explorer**: compare Faithful vs Trap charts side by side and inspect pixel round-trip & distortion metrics.
  2. **Model Findings & Validation**: compare `pixel-calibrated` (100% ceiling), `pixel-naive` (fooled baseline), and evaluated local vision AI models (`qwen3.5:2b`, `qwen3.5:0.8b`).
  3. **Generate & Verify Custom Dataset**: trigger a fresh seeded run live.
  4. **Try-It-Yourself Quiz**: answer a trap chart and compare against `pixel-calibrated` and `pixel-naive`.

## 4. Findings & Wrap-up (2:10 – 2:30)
- Open `FINDINGS.md` and `docs/Visual_Task_Factory_Deck.pdf` to summarize where vision models succeed (clean ranking, faithful bars) and where they break (truncated/dual/inverted axes and exact arithmetic).
