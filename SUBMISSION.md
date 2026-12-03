# Hack2skill Submission Helper

## Challenge Dropdown
- **Track / Challenge:** `Visual Task Factory` (Track 2)

## Project Brief (<= 1024 characters)
> Copy-paste directly into the Hack2skill Brief field:

ChartTrap Twins is an AI-free synthetic chart QA factory that measures how visual traps distort perception and break vision-language models. Real-world charts routinely use truncated, mismatched dual, or inverted Y-axes. Every Twin Pair renders identical seeded data and the exact same question twice: once faithfully and once with a calibrated trap (truncated_axis, dual_axis_truncated, or inverted_axis), quantifying susceptibility via the Trap Susceptibility Index (faithful minus trap accuracy). All 64 tasks across 6 chart types and 11 question types require zero external network access and are independently verified without any AI judge: pure-Python answer recomputation, label-overlap checks, pixel round-trip extraction from rendered PNGs (<= 2 px / 1 pp error), 100% mutation kill rate, and byte-identical repeatability. Includes unified Indigo-Teal static HTML and interactive Gradio photo-analyzer UIs plus empirical findings on Qwen3.5 vision models.

## Tech Stack (<= 1024 characters)
> Copy-paste directly into the Hack2skill Tech Stack field:

Python 3.12, NumPy 2.5.4, Matplotlib 3.11.2 (Agg), Pillow 13.0.0, Gradio 6, Pytest 9, Docker, HTML5/CSS3/Vanilla JS (Indigo-Teal UI), Ollama local VLM evaluation harness (qwen3.5:0.8b, qwen3.5:2b; optional Anthropic/OpenAI providers). No AI model is used for generation or verification.
