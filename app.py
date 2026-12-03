"""Interactive Gradio App for Visual Task Factory: ChartTrap Twins & Photo Analyzer (Vibrant Indigo-Teal Light/Dark UI)."""
import hashlib
import json
import os
import shutil
import tempfile

import gradio as gr
from PIL import Image

from vtf import analyzer, evaluate, pipeline, report, verify

try:
    import spaces
    _gpu_decorator = spaces.GPU
except ImportError:
    def _gpu_decorator(fn=None, **_kwargs):
        return fn if fn is not None else (lambda f: f)

DEFAULT_OUT = "output"

DEFAULT_LIGHT_HEAD = """
<script>
(function () {
    // Default to Light theme on initial load unless the user explicitly toggled theme in this session.
    try {
        if (!sessionStorage.getItem('vtf_theme_chosen')) {
            document.documentElement.classList.remove('dark');
            document.body && document.body.classList.remove('dark');
        }
    } catch (e) {}
})();
</script>
"""

VIBRANT_CSS = """
:root {
    --v-bg: #F6F8FC;
    --v-card: #FFFFFF;
    --v-tint: #EEF2FF;
    --v-sub: #F8FAFC;
    --v-border: #DCE3F0;
    --v-primary: #4F46E5;
    --v-primary-hover: #4338CA;
    --v-teal: #0EA5E9;
    --v-ink: #0F172A;
    --v-muted: #475569;
    --v-th-bg: #EEF2FF;
    --v-th-ink: #1E1B4B;
    --v-sample-bg: #ECFEFF;
    --v-sample-ink: #0369A1;
    --v-sample-border: #7DD3FC;
    --body-background-fill: var(--v-bg);
    --background-fill-primary: var(--v-card);
    --background-fill-secondary: var(--v-sub);
    --block-background-fill: var(--v-card);
    --block-border-color: var(--v-border);
    --body-text-color: var(--v-ink);
    --block-label-text-color: var(--v-ink);
    --block-title-text-color: var(--v-ink);
    --input-background-fill: var(--v-card);
    --input-border-color: var(--v-border);
    --table-even-background-fill: var(--v-sub);
    --table-odd-background-fill: var(--v-card);
}
html.dark, body.dark, .dark {
    --v-bg: #0B1120;
    --v-card: #111827;
    --v-tint: #1E293B;
    --v-sub: #172033;
    --v-border: #334155;
    --v-primary: #6366F1;
    --v-primary-hover: #4F46E5;
    --v-teal: #38BDF8;
    --v-ink: #F8FAFC;
    --v-muted: #CBD5E1;
    --v-th-bg: #1E293B;
    --v-th-ink: #E0E7FF;
    --v-sample-bg: #0F2942;
    --v-sample-ink: #7DD3FC;
    --v-sample-border: #0369A1;
    --body-background-fill: #0B1120;
    --background-fill-primary: #111827;
    --background-fill-secondary: #172033;
    --block-background-fill: #111827;
    --block-border-color: #334155;
    --body-text-color: #F8FAFC;
    --block-label-text-color: #F8FAFC;
    --block-title-text-color: #F8FAFC;
    --input-background-fill: #172033;
    --input-border-color: #334155;
    --table-even-background-fill: #172033;
    --table-odd-background-fill: #111827;
}
html, body, .gradio-container, .main, .wrap {
    background-color: var(--v-bg) !important;
    color: var(--v-ink) !important;
    font-family: system-ui, -apple-system, sans-serif !important;
}
.gradio-container p, .gradio-container li, .gradio-container span, .gradio-container label,
.gradio-container h1, .gradio-container h2, .gradio-container h3, .gradio-container h4,
.gradio-container .prose, .gradio-container .md {
    color: var(--v-ink);
}
.gradio-container code {
    background: var(--v-tint) !important;
    color: var(--v-ink) !important;
    padding: 1px 5px;
    border-radius: 5px;
}
.vtf-banner {
    background: linear-gradient(135deg, #4F46E5 0%, #0EA5E9 100%);
    color: #FFFFFF;
    padding: 22px 26px;
    border-radius: 18px;
    margin-bottom: 10px;
    box-shadow: 0 8px 24px rgba(79, 70, 229, 0.20);
}
.dark .vtf-banner {
    background: linear-gradient(135deg, #312E81 0%, #0369A1 100%);
    box-shadow: 0 8px 24px rgba(2, 6, 23, 0.55);
}
.vtf-banner h1 {
    margin: 0 0 6px 0;
    color: #FFFFFF !important;
    font-size: 26px;
    letter-spacing: -0.01em;
}
.vtf-banner p {
    margin: 0;
    color: #E0F2FE !important;
    font-size: 14.5px;
}
.vtf-loading-box {
    display: flex;
    align-items: center;
    gap: 14px;
    background: var(--v-tint);
    border: 1px solid var(--v-border);
    border-left: 5px solid var(--v-primary);
    color: var(--v-ink);
    padding: 16px 20px;
    border-radius: 14px;
    margin: 10px 0;
    font-weight: 500;
}
.vtf-spinner {
    width: 24px;
    height: 24px;
    border: 3px solid var(--v-border);
    border-top-color: var(--v-primary);
    border-radius: 50%;
    animation: vtf-spin 0.85s linear infinite;
    flex-shrink: 0;
}
@keyframes vtf-spin {
    to { transform: rotate(360deg); }
}
.vtf-report-card {
    background: var(--v-card) !important;
    border: 1px solid var(--v-border) !important;
    border-left: 5px solid var(--v-teal) !important;
    border-radius: 16px;
    padding: 20px 24px;
    margin-top: 8px;
    color: var(--v-ink) !important;
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.05);
}
/* Uniform fill inside upload dropzone so there are no mismatched white side bars */
.vtf-upload-box .image-container,
.vtf-upload-box .upload-container,
.vtf-upload-box .empty,
.vtf-upload-box [data-testid="image"],
.vtf-upload-box .wrap {
    background: var(--v-sub) !important;
    background-color: var(--v-sub) !important;
    width: 100% !important;
}
.vtf-upload-box .upload-container,
.vtf-upload-box [data-testid="image"] > div {
    border: 2px dashed var(--v-border) !important;
    border-radius: 14px !important;
    background: var(--v-sub) !important;
}
/* Adapt synthetic chart PNGs seamlessly when Dark theme is toggled */
.dark .vtf-chart-img img {
    filter: invert(0.925) hue-rotate(180deg) saturate(1.15);
    border-radius: 10px;
}
.gr-box, .gr-panel, .block, .form {
    background-color: var(--v-card) !important;
    border-color: var(--v-border) !important;
}
input, textarea, select {
    background-color: var(--v-sub) !important;
    color: var(--v-ink) !important;
    border-color: var(--v-border) !important;
}
button.primary {
    background: linear-gradient(135deg, #4F46E5 0%, #2563EB 100%) !important;
    color: #FFFFFF !important;
    border: none !important;
    font-weight: 600 !important;
    box-shadow: 0 4px 12px rgba(79, 70, 229, 0.22);
}
button.primary:hover {
    background: linear-gradient(135deg, #4338CA 0%, #1D4ED8 100%) !important;
}
button.vtf-sample-btn {
    background: var(--v-sample-bg) !important;
    color: var(--v-sample-ink) !important;
    border: 1px solid var(--v-sample-border) !important;
    font-weight: 600 !important;
}
button.vtf-theme-btn {
    background: var(--v-tint) !important;
    color: var(--v-ink) !important;
    border: 1px solid var(--v-border) !important;
    font-weight: 600 !important;
}
.vtf-samples-wrap {
    background: var(--v-sub) !important;
    border: 1px solid var(--v-border) !important;
    border-radius: 14px;
    padding: 12px;
    margin-top: 6px;
}
.tab-nav button {
    color: var(--v-muted) !important;
    background: transparent !important;
    font-weight: 500 !important;
}
.tab-nav button.selected {
    color: var(--v-primary) !important;
    border-bottom: 2px solid var(--v-primary) !important;
    font-weight: 700 !important;
}
table, td {
    background-color: var(--v-card) !important;
    color: var(--v-ink) !important;
    border-color: var(--v-border) !important;
}
th {
    background-color: var(--v-th-bg) !important;
    color: var(--v-th-ink) !important;
    border-color: var(--v-border) !important;
}
"""

VIBRANT_THEME = gr.themes.Soft(
    primary_hue="indigo",
    secondary_hue="cyan",
    neutral_hue="slate",
)

TOGGLE_THEME_JS = """
() => {
    const root = document.documentElement;
    const body = document.body;
    const isDark = root.classList.contains('dark') || body.classList.contains('dark');
    if (isDark) {
        root.classList.remove('dark');
        body.classList.remove('dark');
    } else {
        root.classList.add('dark');
        body.classList.add('dark');
    }
    try { sessionStorage.setItem('vtf_theme_chosen', '1'); } catch (e) {}
    return [];
}
"""


@_gpu_decorator
def _zerogpu_ready():
    return "Worker ready"


def _manifest(root):
    h = hashlib.sha256()
    for dp, _, fs in sorted(os.walk(root)):
        for f in sorted(fs):
            h.update(f.encode())
            with open(os.path.join(dp, f), "rb") as fp:
                h.update(fp.read())
    return h.hexdigest()


def toggle_samples(is_open: bool):
    new_state = not bool(is_open)
    btn_label = "Hide Sample Charts ▴" if new_state else "Try Sample Charts ▾"
    return new_state, gr.update(visible=new_state), gr.update(value=btn_label)


def analyze_photo_stream(image_path: str, question: str, model_name: str):
    """Yield a visible loading banner immediately, then output the visual report below the photo."""
    if not image_path:
        yield (
            gr.update(value="", visible=False),
            gr.update(value="_Upload a photo or chart above to generate its visual analysis report._", visible=True),
            gr.update(value=None, visible=False),
        )
        return

    loading_html = (
        "<div class='vtf-loading-box'>"
        "<div class='vtf-spinner'></div>"
        "<div>"
        f"<strong>Analyzing photo...</strong> Extracting pixel telemetry and inspecting visual content with <code>{model_name}</code>. "
        "Your report will appear right below."
        "</div>"
        "</div>"
    )
    yield (
        gr.update(value=loading_html, visible=True),
        gr.update(value="", visible=False),
        gr.update(value=None, visible=False),
    )

    try:
        res = analyzer.analyze_image(image_path, question or "", model_name)
        yield (
            gr.update(value="", visible=False),
            gr.update(value=res["report_md"], visible=True),
            gr.update(value=res["report_path"], visible=True),
        )
    except Exception as exc:
        yield (
            gr.update(value="", visible=False),
            gr.update(value=f"### Analysis Error\nCould not analyze uploaded photo: `{exc}`", visible=True),
            gr.update(value=None, visible=False),
        )


def run_full_pipeline(seed: int, pairs: int, singles: int, outdir: str):
    """Run generation, verification, mutation testing, determinism check, and baseline evaluation."""
    shutil.rmtree(outdir, ignore_errors=True)
    log = []
    tasks, rejects = pipeline.build(seed, (pairs, singles), outdir, log)
    imgs = {t["id"]: verify.load(os.path.join(outdir, t["image"])) for t in tasks}
    vres = {t["id"]: verify.verify_task(t, imgs[t["id"]]) for t in tasks}
    if not all(r["ok"] for r in vres.values()):
        raise RuntimeError("One or more generated tasks failed verification.")

    mut = verify.mutation_test(tasks, imgs, seed)

    tmp = tempfile.mkdtemp(prefix="vtf_det_")
    try:
        pipeline.build(seed, (pairs, singles), tmp, [])
        with open(os.path.join(outdir, "tasks.jsonl"), "r", encoding="utf-8") as f1:
            d1 = hashlib.sha256((_manifest(os.path.join(outdir, "images")) + f1.read()).encode()).hexdigest()
        with open(os.path.join(tmp, "tasks.jsonl"), "r", encoding="utf-8") as f2:
            d2 = hashlib.sha256((_manifest(os.path.join(tmp, "images")) + f2.read()).encode()).hexdigest()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    ev = evaluate.run(tasks, outdir, ["pixel-calibrated", "pixel-naive"])
    ev_summary = {k: {x: y for x, y in v.items() if x not in ("per_task", "predictions")} for k, v in ev.items()}
    vr = dict(
        seed=seed,
        tasks=len(tasks),
        twin_pairs=pairs,
        rejected_and_regenerated=rejects,
        all_final_tasks_pass=True,
        max_pixel_error=round(max(r["max_err"] for r in vres.values()), 2),
        mutation_testing=mut,
        deterministic_rerun_identical=(d1 == d2),
        output_digest=d1,
    )

    val_dir = os.path.join(outdir, "validation")
    os.makedirs(val_dir, exist_ok=True)
    with open(os.path.join(val_dir, "rejects.log"), "w", encoding="utf-8") as f:
        for r in log:
            f.write(json.dumps(r) + "\n")
    with open(os.path.join(val_dir, "validation_report.json"), "w", encoding="utf-8") as f:
        json.dump(vr, f, indent=2)
    with open(os.path.join(val_dir, "eval_results.json"), "w", encoding="utf-8") as f:
        json.dump(ev_summary, f, indent=2)

    stats = [
        ["tasks", len(tasks)],
        ["twin pairs", pairs],
        ["rejected & regenerated", rejects],
        ["mutant kill rate", f"{mut['kill_rate'] * 100:.0f}%"],
        ["identical on re-run", "yes" if d1 == d2 else "NO"],
        ["max pixel error", f"{vr['max_pixel_error']}"],
    ]
    report.build(tasks, vres, stats, ev_summary, "Interactive Gradio run.", os.path.join(outdir, "index.html"))
    return tasks, vr, ev_summary


def ensure_default_dataset():
    tasks_path = os.path.join(DEFAULT_OUT, "tasks.jsonl")
    vr_path = os.path.join(DEFAULT_OUT, "validation", "validation_report.json")
    ev_path = os.path.join(DEFAULT_OUT, "validation", "eval_results.json")
    if not (os.path.exists(tasks_path) and os.path.exists(vr_path) and os.path.exists(ev_path)):
        run_full_pipeline(2026, 20, 24, DEFAULT_OUT)


def load_dataset(outdir: str):
    with open(os.path.join(outdir, "tasks.jsonl"), "r", encoding="utf-8") as f:
        tasks = [json.loads(line) for line in f if line.strip()]
    with open(os.path.join(outdir, "validation", "validation_report.json"), "r", encoding="utf-8") as f:
        vr = json.load(f)
    with open(os.path.join(outdir, "validation", "eval_results.json"), "r", encoding="utf-8") as f:
        ev = json.load(f)
    return tasks, vr, ev


def group_tasks(tasks, filter_kind: str = "All"):
    groups = {}
    for t in tasks:
        key = t["pair"] or t["id"]
        groups.setdefault(key, []).append(t)

    items = []
    for key, g in groups.items():
        t0 = g[0]
        if filter_kind == "Twin Pairs" and len(g) != 2:
            continue
        if filter_kind == "Singles" and len(g) != 1:
            continue
        if filter_kind in ("truncated_axis", "dual_axis_truncated", "inverted_axis"):
            if not any(x["trap"] == filter_kind for x in g):
                continue
        elif filter_kind not in ("All", "Twin Pairs", "Singles") and t0["chart"] != filter_kind:
            continue
        kind_tag = "Twin Pair" if len(g) == 2 else "Single"
        qtext = t0["question"]["text"]
        short_q = qtext if len(qtext) <= 56 else qtext[:53] + "..."
        label = f"{key} | {kind_tag} | {t0['chart']} | {t0['question']['qtype']} — {short_q}"
        items.append((label, key))
    return items, groups


def format_summary_md(vr: dict, ev: dict) -> str:
    mut = vr["mutation_testing"]
    lines = [
        f"### Dataset & Verification Summary (Seed `{vr['seed']}`)",
        f"- **Tasks:** {vr['tasks']} total ({vr['twin_pairs']} twin pairs + {vr['tasks'] - 2 * vr['twin_pairs']} singles)",
        f"- **Rejected & Regenerated during build:** {vr['rejected_and_regenerated']}",
        f"- **Max Pixel Round-Trip Error:** `{vr['max_pixel_error']}` (tolerance: 2.0 px, 1.0 pp for pies)",
        f"- **Mutation Kill Rate:** `{mut['kill_rate'] * 100:.0f}%` ({mut['answer_killed']}/{mut['answer_mutants']} answer mutants, {mut['data_killed']}/{mut['data_mutants']} data mutants)",
        f"- **Deterministic Re-run Identical:** `{'Yes' if vr['deterministic_rerun_identical'] else 'No'}` (SHA-256 `{vr['output_digest'][:16]}...`)",
    ]
    for name, m in ev.items():
        lines.append(
            f"- **{name}** (n={m.get('evaluated_tasks', '-')}): Overall `{m['accuracy'] * 100:.1f}%` | "
            f"Faithful `{m['faithful_acc'] * 100:.1f}%` vs Trap `{m['trap_acc'] * 100:.1f}%` | TSI `{m['trap_susceptibility_index']:.3f}`"
        )
    return "\n".join(lines)


def build_eval_rows(ev: dict):
    rows = []
    for name, m in ev.items():
        rows.append([
            name,
            m.get("evaluated_tasks", "-"),
            f"{m['accuracy'] * 100:.1f}%",
            f"{m['faithful_acc'] * 100:.1f}%",
            f"{m['trap_acc'] * 100:.1f}%",
            f"{m['trap_susceptibility_index']:.3f}",
        ])
    return rows


def build_breakdown_rows(ev: dict):
    providers = list(ev.keys())
    headers = ["Dimension", "Category"] + providers
    rows = []
    for dim in ("chart", "qtype", "trap"):
        keys = sorted({k for p in providers for k in ev[p].get("by", {}).get(dim, {}).keys()})
        for k in keys:
            row = [dim, k]
            for p in providers:
                val = ev[p].get("by", {}).get(dim, {}).get(k)
                row.append(f"{val * 100:.1f}%" if val is not None else "-")
            rows.append(row)
    return headers, rows


def _resolve_group_data(outdir: str, group_key: str):
    tasks, _, _ = load_dataset(outdir)
    _, groups = group_tasks(tasks, "All")
    if not group_key or group_key not in groups:
        return None, "Chart A", None, "Chart B", False, "Select a task from the dropdown."

    g = groups[group_key]
    t0 = g[0]
    img0_path = os.path.join(outdir, t0["image"])
    img0 = Image.open(img0_path).convert("RGB")
    arr0 = verify.load(img0_path)
    vr0 = verify.verify_task(t0, arr0)
    cal0 = evaluate.predict_pixels(t0, arr0, naive=False)
    naive0 = evaluate.predict_pixels(t0, arr0, naive=True)
    cal0_ok = evaluate.score(t0, cal0)
    naive0_ok = evaluate.score(t0, naive0)

    tol_str = f"±{t0['tolerance']}" if t0["tolerance"] else "exact"
    err_unit = "pp" if t0["chart"] == "pie" else "px"

    lines = [
        f"### {group_key}: {t0['question']['text']}",
        f"- **Ground-Truth Answer:** `{t0['answer']}` ({tol_str})",
        f"- **Chart Type:** `{t0['chart']}` | **Question Type:** `{t0['question']['qtype']}` | **Labeled:** `{t0['spec']['labeled']}`",
        "",
        f"#### {'Faithful Twin' if len(g) == 2 else 'Single Task'} (`{t0['id']}` — trap: `{t0['trap']}`)",
        f"- **Verification:** schema=`{vr0['schema']}`, recompute=`{vr0['recompute']}`, "
        f"pixel round-trip=`{vr0['max_err']:.2f} {err_unit}`, decidable=`{vr0['decidable']}`",
        f"- **Readers:** `pixel-calibrated` -> `{cal0}` ({'PASS' if cal0_ok else 'FAIL'}) | "
        f"`pixel-naive` -> `{naive0}` ({'PASS' if naive0_ok else 'FAIL'})",
    ]

    if len(g) == 2:
        t1 = g[1]
        img1_path = os.path.join(outdir, t1["image"])
        img1 = Image.open(img1_path).convert("RGB")
        arr1 = verify.load(img1_path)
        vr1 = verify.verify_task(t1, arr1)
        cal1 = evaluate.predict_pixels(t1, arr1, naive=False)
        naive1 = evaluate.predict_pixels(t1, arr1, naive=True)
        cal1_ok = evaluate.score(t1, cal1)
        naive1_ok = evaluate.score(t1, naive1)
        dist = t1.get("distortion_factor", 1.0)
        dist_note = "Y-axis inverted top-to-bottom" if dist < 0 else f"`{dist}x` visual distortion"

        lines += [
            "",
            f"#### Trap Twin (`{t1['id']}` — trap: `{t1['trap']}`, {dist_note})",
            f"- **Verification:** schema=`{vr1['schema']}`, recompute=`{vr1['recompute']}`, "
            f"pixel round-trip=`{vr1['max_err']:.2f} {err_unit}`, decidable=`{vr1['decidable']}`",
            f"- **Readers:** `pixel-calibrated` -> `{cal1}` ({'PASS' if cal1_ok else 'FAIL'}) | "
            f"`pixel-naive` -> `{naive1}` ({'PASS' if naive1_ok else 'FAIL'})",
        ]
        return (
            img0,
            f"Faithful ({t0['id']}: trap={t0['trap']})",
            img1,
            f"Trap ({t1['id']}: trap={t1['trap']})",
            True,
            "\n".join(lines),
        )

    return (
        img0,
        f"Single ({t0['id']}: trap={t0['trap']})",
        None,
        "Trap Chart",
        False,
        "\n".join(lines),
    )


def inspect_group(outdir: str, group_key: str):
    img0, lbl0, img1, lbl1, vis1, md = _resolve_group_data(outdir, group_key)
    return (
        gr.update(value=img0, label=lbl0),
        gr.update(value=img1, visible=vis1, label=lbl1),
        md,
    )


def on_filter_change(outdir: str, filter_kind: str):
    tasks, _, _ = load_dataset(outdir)
    choices, _ = group_tasks(tasks, filter_kind)
    first_val = choices[0][1] if choices else None
    img_a, img_b, md = inspect_group(outdir, first_val)
    return gr.update(choices=choices, value=first_val), img_a, img_b, md


def load_quiz_task(outdir: str, task_id: str):
    tasks, _, _ = load_dataset(outdir)
    t = next((x for x in tasks if x["id"] == task_id), None)
    if t is None:
        return None, "Select a task."
    img = Image.open(os.path.join(outdir, t["image"])).convert("RGB")
    tol_note = f"Tolerance: ±{t['tolerance']}" if t["tolerance"] else "Exact match required"
    prompt = f"**Task `{t['id']}` ({t['chart']})**\n\n### {t['question']['text']}\n\n_{tol_note}_"
    return img, prompt


def check_quiz_answer(outdir: str, task_id: str, user_answer: str):
    if not user_answer or not user_answer.strip():
        return "Please enter an answer first."
    tasks, _, _ = load_dataset(outdir)
    t = next((x for x in tasks if x["id"] == task_id), None)
    if t is None:
        return "Task not found."

    raw = user_answer.strip()
    parsed = raw
    if t["answer_type"] == "number":
        try:
            parsed = float(raw)
        except ValueError:
            return f"Expected a numeric answer (e.g. `{t['answer']}`), got `{raw}`."

    ok = evaluate.score(t, parsed)
    arr = verify.load(os.path.join(outdir, t["image"]))
    cal = evaluate.predict_pixels(t, arr, naive=False)
    naive = evaluate.predict_pixels(t, arr, naive=True)

    verdict = "Correct!" if ok else "Incorrect (watch out for truncated, dual, or inverted axes!)."
    tol_str = f"±{t['tolerance']}" if t["tolerance"] else "exact"
    return (
        f"### {verdict}\n"
        f"- **Your Answer:** `{raw}`\n"
        f"- **Ground Truth:** `{t['answer']}` ({tol_str})\n"
        f"- **Trap on this chart:** `{t['trap']}`\n"
        f"- **`pixel-calibrated` (axis-aware):** `{cal}` ({'PASS' if evaluate.score(t, cal) else 'FAIL'})\n"
        f"- **`pixel-naive` (assumes standard zero-based axis):** `{naive}` ({'PASS' if evaluate.score(t, naive) else 'FAIL'})"
    )


def on_generate(seed: int, pairs: int, singles: int):
    try:
        new_dir = tempfile.mkdtemp(prefix="vtf_hf_")
        tasks, vr, ev = run_full_pipeline(int(seed), int(pairs), int(singles), new_dir)
        choices, _ = group_tasks(tasks, "All")
        first_val = choices[0][1] if choices else None
        img_a, img_b, task_md = inspect_group(new_dir, first_val)

        quiz_choices = [(f"{t['id']} | {t['chart']} | trap={t['trap']} — {t['question']['text'][:55]}", t["id"]) for t in tasks]
        q_first = quiz_choices[0][1] if quiz_choices else None
        q_img, q_prompt = load_quiz_task(new_dir, q_first)
        bd_headers, bd_rows = build_breakdown_rows(ev)

        return (
            new_dir,
            f"Generated {vr['tasks']} tasks in `{new_dir}` (seed={vr['seed']}, mutant kill rate={vr['mutation_testing']['kill_rate']*100:.0f}%).",
            vr,
            format_summary_md(vr, ev),
            build_eval_rows(ev),
            gr.update(value=bd_rows, headers=bd_headers),
            gr.update(value="All"),
            gr.update(choices=choices, value=first_val),
            img_a,
            img_b,
            task_md,
            gr.update(choices=quiz_choices, value=q_first),
            q_img,
            q_prompt,
            "",
        )
    except Exception as exc:
        raise gr.Error(f"Generation failed: {exc}")


ensure_default_dataset()
_init_tasks, _init_vr, _init_ev = load_dataset(DEFAULT_OUT)
_init_choices, _ = group_tasks(_init_tasks, "All")
_init_first = _init_choices[0][1]
_init_img_a, _init_lbl_a, _init_img_b, _init_lbl_b, _init_vis_b, _init_task_md = _resolve_group_data(DEFAULT_OUT, _init_first)
_init_quiz_choices = [(f"{t['id']} | {t['chart']} | trap={t['trap']} — {t['question']['text'][:55]}", t["id"]) for t in _init_tasks]
_init_quiz_img, _init_quiz_prompt = load_quiz_task(DEFAULT_OUT, _init_quiz_choices[0][1])
_init_bd_headers, _init_bd_rows = build_breakdown_rows(_init_ev)

with gr.Blocks(title="Visual Task Factory: ChartTrap Twins") as demo:
    active_dir = gr.State(DEFAULT_OUT)
    samples_open = gr.State(False)

    with gr.Row():
        gr.HTML(
            "<div class='vtf-banner'>"
            "<h1>Visual Task Factory: ChartTrap Twins &amp; Photo Analyzer</h1>"
            "<p>Upload any chart or photo for instant visual inspection &amp; trap auditing, or explore verified ChartTrap Twin pairs.</p>"
            "</div>"
        )
    with gr.Row():
        theme_btn = gr.Button("Toggle Dark / Light Theme", elem_classes=["vtf-theme-btn"], size="sm")

    with gr.Tabs():
        with gr.Tab("Upload & Analyze Photo"):
            gr.Markdown(
                "Upload **any photo, chart, receipt, or diagram** below. Analysis starts automatically on upload "
                "(or click **Analyze Photo**) and displays the visual description, trap audit, and downloadable report directly underneath."
            )
            upload_img = gr.Image(
                type="filepath",
                label="Input Photo / Chart",
                height=380,
                sources=["upload", "clipboard"],
                elem_classes=["vtf-upload-box"],
            )
            with gr.Row():
                upload_question = gr.Textbox(
                    label="Optional Question About This Photo",
                    placeholder="e.g. Is the Y-axis truncated? What is the highest value?",
                    scale=3,
                )
                upload_model = gr.Dropdown(
                    choices=[
                        ("Qwen 3.5 0.8B (Fast)", "qwen3.5:0.8b"),
                        ("Qwen 3.5 2B (Detailed)", "qwen3.5:2b"),
                    ],
                    value="qwen3.5:0.8b",
                    label="Vision Model",
                    scale=1,
                )
            with gr.Row():
                analyze_btn = gr.Button("Analyze Photo", variant="primary", scale=2)
                samples_toggle_btn = gr.Button("Try Sample Charts ▾", elem_classes=["vtf-sample-btn"], scale=1)

            sample_paths = [
                p for p in (
                    os.path.join(DEFAULT_OUT, "images", "P001b.png"),
                    os.path.join(DEFAULT_OUT, "images", "P005b.png"),
                )
                if os.path.exists(p)
            ]
            with gr.Column(visible=False, elem_classes=["vtf-samples-wrap"]) as samples_panel:
                if sample_paths:
                    gr.Examples(
                        examples=[[p, "Is this chart misleading? Explain the scale and key values.", "qwen3.5:0.8b"] for p in sample_paths],
                        inputs=[upload_img, upload_question, upload_model],
                        label="Click a Sample Chart to Load It",
                    )

            analysis_loading = gr.HTML(value="", visible=False)
            analysis_output = gr.Markdown(
                value="_Upload a photo above to view its visual analysis report and description here._",
                elem_classes=["vtf-report-card"],
                visible=True,
            )
            analysis_file = gr.File(label="Download Visual Report (.md)", visible=False)

        with gr.Tab("Twin Trap Pairs & Task Explorer"):
            with gr.Row():
                filter_dd = gr.Dropdown(
                    choices=[
                        "All", "Twin Pairs", "Singles",
                        "bar", "grouped", "line", "dual", "stacked", "pie",
                        "truncated_axis", "dual_axis_truncated", "inverted_axis",
                    ],
                    value="All",
                    label="Filter Tasks",
                    scale=1,
                )
                task_dd = gr.Dropdown(
                    choices=_init_choices,
                    value=_init_first,
                    label="Select Twin Pair or Single Task",
                    scale=3,
                )

            with gr.Row():
                img_left = gr.Image(value=_init_img_a, label=_init_lbl_a, type="pil", interactive=False, elem_classes=["vtf-chart-img"])
                img_right = gr.Image(value=_init_img_b, label=_init_lbl_b, visible=_init_vis_b, type="pil", interactive=False, elem_classes=["vtf-chart-img"])

            task_details = gr.Markdown(_init_task_md)

        with gr.Tab("Model Findings & Validation"):
            summary_md = gr.Markdown(format_summary_md(_init_vr, _init_ev))
            eval_df = gr.Dataframe(
                value=build_eval_rows(_init_ev),
                headers=["Reader / Model", "Tasks", "Overall", "Faithful Twins", "Trap Twins", "Trap Susceptibility Index"],
                interactive=False,
                label="Reader & Vision Model Comparison",
            )
            breakdown_df = gr.Dataframe(
                value=_init_bd_rows,
                headers=_init_bd_headers,
                interactive=False,
                label="Accuracy Breakdown by Chart, Question Type, and Trap",
            )

        with gr.Tab("Generate & Verify Custom Dataset"):
            gr.Markdown(
                "Run the full AI-free pipeline with custom parameters: deterministic chart rendering, "
                "pure-Python answer recomputation, pixel round-trip verification (<= 2 px / 1 pp), "
                "mutation testing, and byte-identical repeatability check."
            )
            with gr.Row():
                seed_in = gr.Number(value=2026, precision=0, label="Seed")
                pairs_in = gr.Slider(minimum=4, maximum=30, step=1, value=20, label="Twin Pairs")
                singles_in = gr.Slider(minimum=4, maximum=32, step=1, value=24, label="Singles")
            gen_btn = gr.Button("Run Pipeline & Verify", variant="primary")
            gen_status = gr.Markdown("")
            gen_report_json = gr.JSON(value=_init_vr, label="Validation Report JSON")

        with gr.Tab("Try-It-Yourself Quiz"):
            gr.Markdown("Can you spot truncated, dual-axis, and inverted-axis traps? Pick a task, read the chart, and test your answer.")
            quiz_dd = gr.Dropdown(choices=_init_quiz_choices, value=_init_quiz_choices[0][1], label="Choose a Chart Task")
            with gr.Row():
                quiz_img = gr.Image(value=_init_quiz_img, label="Chart", type="pil", interactive=False, scale=2, elem_classes=["vtf-chart-img"])
                with gr.Column(scale=1):
                    quiz_prompt = gr.Markdown(_init_quiz_prompt)
                    quiz_ans = gr.Textbox(label="Your Answer", placeholder="Enter number or category...")
                    quiz_btn = gr.Button("Check Answer", variant="primary")
                    quiz_feedback = gr.Markdown("")

    theme_btn.click(fn=None, inputs=None, outputs=None, js=TOGGLE_THEME_JS)
    samples_toggle_btn.click(
        fn=toggle_samples,
        inputs=[samples_open],
        outputs=[samples_open, samples_panel, samples_toggle_btn],
    )
    upload_img.upload(
        fn=analyze_photo_stream,
        inputs=[upload_img, upload_question, upload_model],
        outputs=[analysis_loading, analysis_output, analysis_file],
        show_progress="full",
    )
    analyze_btn.click(
        fn=analyze_photo_stream,
        inputs=[upload_img, upload_question, upload_model],
        outputs=[analysis_loading, analysis_output, analysis_file],
        show_progress="full",
    )
    filter_dd.change(fn=on_filter_change, inputs=[active_dir, filter_dd], outputs=[task_dd, img_left, img_right, task_details])
    task_dd.change(fn=inspect_group, inputs=[active_dir, task_dd], outputs=[img_left, img_right, task_details])
    gen_btn.click(
        fn=on_generate,
        inputs=[seed_in, pairs_in, singles_in],
        outputs=[
            active_dir, gen_status, gen_report_json, summary_md, eval_df, breakdown_df,
            filter_dd, task_dd, img_left, img_right, task_details, quiz_dd, quiz_img, quiz_prompt, quiz_feedback,
        ],
    )
    quiz_dd.change(fn=load_quiz_task, inputs=[active_dir, quiz_dd], outputs=[quiz_img, quiz_prompt])
    quiz_btn.click(fn=check_quiz_answer, inputs=[active_dir, quiz_dd, quiz_ans], outputs=[quiz_feedback])

if __name__ == "__main__":
    # Ensure localhost self-checks bypass proxy variables if present.
    for _k in ("NO_PROXY", "no_proxy"):
        _cur = os.environ.get(_k, "")
        _extra = "127.0.0.1,localhost"
        os.environ[_k] = f"{_cur},{_extra}".strip(",") if _cur else _extra
    demo.launch(theme=VIBRANT_THEME, css=VIBRANT_CSS, head=DEFAULT_LIGHT_HEAD)
