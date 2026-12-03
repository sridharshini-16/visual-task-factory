"""Interactive Gradio App for Visual Task Factory: ChartTrap Twins (Caffe Latte UI)."""
import hashlib
import json
import os
import shutil
import tempfile

import gradio as gr
from PIL import Image

from vtf import evaluate, pipeline, report, verify

try:
    import spaces
    _gpu_decorator = spaces.GPU
except ImportError:
    def _gpu_decorator(fn=None, **_kwargs):
        return fn if fn is not None else (lambda f: f)

DEFAULT_OUT = "output"

CAFFE_LATTE_CSS = """
:root {
    --latte-cream: #FEF3E2;
    --latte-foam: #E6C9A8;
    --latte-caramel: #B8946F;
    --latte-roast: #7A5A3A;
    --latte-espresso: #3D2817;
}
body, .gradio-container {
    background-color: #FEF3E2 !important;
    color: #3D2817 !important;
    font-family: system-ui, -apple-system, sans-serif !important;
}
.vtf-banner {
    background: #3D2817;
    color: #FEF3E2;
    padding: 22px 26px;
    border-radius: 16px;
    margin-bottom: 12px;
}
.vtf-banner h1 {
    margin: 0 0 6px 0;
    color: #FEF3E2 !important;
    font-size: 26px;
}
.vtf-banner p {
    margin: 0;
    color: #E6C9A8 !important;
}
.vtf-swatches {
    display: flex;
    gap: 8px;
    margin-top: 12px;
}
.vtf-swatches span {
    width: 24px;
    height: 24px;
    border-radius: 6px;
    display: inline-block;
    border: 1px solid #B8946F;
}
button.primary {
    background: #7A5A3A !important;
    color: #FEF3E2 !important;
    border-color: #7A5A3A !important;
}
button.primary:hover {
    background: #3D2817 !important;
}
"""

CAFFE_LATTE_THEME = gr.themes.Soft(
    primary_hue=gr.themes.Color(
        c50="#FEF3E2",
        c100="#F7E5CB",
        c200="#E6C9A8",
        c300="#D1AD88",
        c400="#B8946F",
        c500="#7A5A3A",
        c600="#65492E",
        c700="#503822",
        c800="#3D2817",
        c900="#2B1B0F",
        c950="#1C1109",
    ),
    neutral_hue=gr.themes.Color(
        c50="#FEF3E2",
        c100="#F5E4CC",
        c200="#E6C9A8",
        c300="#CFAF8B",
        c400="#B8946F",
        c500="#7A5A3A",
        c600="#5E442C",
        c700="#4A3420",
        c800="#3D2817",
        c900="#291A0E",
        c950="#1A1008",
    ),
)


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

    gr.HTML(
        "<div class='vtf-banner'>"
        "<h1>Visual Task Factory: ChartTrap Twins</h1>"
        "<p>Synthetic chart QA where every answer is computed from seeded data and independently verified from pixels — "
        "comparing faithful vs trap twin pairs (truncated, dual-axis truncated, inverted-axis) to measure Trap Susceptibility Index.</p>"
        "<div class='vtf-swatches'>"
        "<span style='background:#FEF3E2'></span><span style='background:#E6C9A8'></span>"
        "<span style='background:#B8946F'></span><span style='background:#7A5A3A'></span>"
        "<span style='background:#3D2817'></span>"
        "</div></div>"
    )

    with gr.Tabs():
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
                img_left = gr.Image(value=_init_img_a, label=_init_lbl_a, type="pil", interactive=False)
                img_right = gr.Image(value=_init_img_b, label=_init_lbl_b, visible=_init_vis_b, type="pil", interactive=False)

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
                quiz_img = gr.Image(value=_init_quiz_img, label="Chart", type="pil", interactive=False, scale=2)
                with gr.Column(scale=1):
                    quiz_prompt = gr.Markdown(_init_quiz_prompt)
                    quiz_ans = gr.Textbox(label="Your Answer", placeholder="Enter number or category...")
                    quiz_btn = gr.Button("Check Answer", variant="primary")
                    quiz_feedback = gr.Markdown("")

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
    demo.launch(theme=CAFFE_LATTE_THEME, css=CAFFE_LATTE_CSS)
