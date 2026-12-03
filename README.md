# Visual Task Factory (Track 2): ChartTrap Twins

Synthetic chart question-answering tasks where **every answer is computed from seeded data and independently verified from the image's pixels, with no AI judge**.

**Practical problem:** dashboards and reports routinely use truncated axes and dual axes. Models (and people) misread magnitudes from them. We generate matched pairs to measure exactly that.

## Unique feature: Twin Trap Pairs + pixel round-trip verification
- Each pair has the same data and the same question, rendered once faithfully and once with a trap (truncated axis, or a truncated right axis on a dual-axis chart). The score gap is the **Trap Susceptibility Index** (faithful accuracy minus trap accuracy).
- Every image is checked by recovering the chart data from pixels alone (bar/segment/marker/wedge detection) and confirming it matches the spec and decides the answer.

## Run (one command)
```
pip install -r requirements.txt
python run.py            # or: docker build -t vtf . && docker run --rm -v $PWD/output:/app/output vtf
```
Defaults: seed 2026, 20 twin pairs + 24 singles = 64 tasks. Options: `--seed --pairs --singles --out --models`.
Exit code is non-zero if determinism or mutation testing fails. Open `output/index.html` for the gallery UI (Caffe Latte palette).

## What is generated
Charts: bar, grouped, stacked, line, dual-axis, pie. Question types: lookup, highest/lowest, k-th highest, difference, ratio, total, category total, share, largest increase. Labeled (exact) and unlabeled (tolerance) variants. No network access or credentials needed.

## Validation (see `output/validation/` and `FINDINGS.md`)
1. Schema check. 2. Independent pure-Python answer recomputation. 3. Pixel round-trip (max error 2 px, 1 pp for pies) and answer decidability from the image. 4. Duplicate filtering. 5. Mutation testing (wrong answers and wrong data must be rejected). 6. Same-seed re-run must be byte-identical. Failures are regenerated and logged with reasons in `rejects.log`.

## Layout
`vtf/gen.py` generator, `vtf/verify.py` verifier and mutation tests, `vtf/evaluate.py` evaluation harness, `vtf/report.py` UI, `run.py` entry point, `make_findings.py` writes `FINDINGS.md`, `TECHNICAL.md` design notes.

## Honest limits
- No commercial vision model was evaluated by the author (no API key in the build environment). Included baselines are non-AI readers. The optional Anthropic provider (`--models anthropic:<model-id>`, needs `ANTHROPIC_API_KEY`) is written but untested.
- Docker was not available in the build environment, so the Dockerfile is untested; the pipeline was run with Python 3.12.
- Walkthrough video and PDF deck are not included and must be recorded/made separately.
