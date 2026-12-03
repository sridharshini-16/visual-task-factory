"""One command: python run.py [--seed 2026] [--pairs 20] [--singles 24] [--out output] [--models ollama:qwen3.5:2b ...]"""
import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
from vtf import pipeline, verify, evaluate, report


def manifest(root):
    h = hashlib.sha256()
    for dp, _, fs in sorted(os.walk(root)):
        for f in sorted(fs):
            h.update(f.encode())
            with open(os.path.join(dp, f), "rb") as fp:
                h.update(fp.read())
    return h.hexdigest()


def select_benchmark_subset(tasks, limit):
    """Select a balanced subset covering all pair charts/traps and single chart types."""
    if not limit or limit >= len(tasks):
        return None
    pairs = {}
    singles = []
    for t in tasks:
        if t["pair"]:
            pairs.setdefault(t["pair"], []).append(t)
        else:
            singles.append(t)
    picked = []
    # Pick pairs evenly (2 tasks per pair) up to ~70% of budget, then singles.
    pair_budget = max(2, int(limit * 0.7))
    for g in pairs.values():
        if len(picked) + len(g) <= pair_budget:
            picked.extend(g)
    for t in singles:
        if len(picked) < limit:
            picked.append(t)
    return {t["id"] for t in picked}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--pairs", type=int, default=20)
    ap.add_argument("--singles", type=int, default=24)
    ap.add_argument("--out", default="output")
    ap.add_argument(
        "--models",
        nargs="*",
        default=[],
        help="Optional extra vision providers: ollama:<model>, ollama-think:<model>, anthropic:<model>, openai:<model>",
    )
    ap.add_argument(
        "--eval-limit",
        type=int,
        default=0,
        help="Evaluate extra --models on a balanced fixed subset of N tasks (0 = all tasks). Baselines always run on all tasks.",
    )
    a = ap.parse_args()

    shutil.rmtree(a.out, ignore_errors=True)
    log = []
    tasks, rejects = pipeline.build(a.seed, (a.pairs, a.singles), a.out, log)
    imgs = {t["id"]: verify.load(os.path.join(a.out, t["image"])) for t in tasks}
    vres = {t["id"]: verify.verify_task(t, imgs[t["id"]]) for t in tasks}
    assert all(r["ok"] for r in vres.values()), "Verification failed on final tasks"

    mut = verify.mutation_test(tasks, imgs, a.seed)

    tmp = tempfile.mkdtemp(prefix="vtf_det_")
    try:
        pipeline.build(a.seed, (a.pairs, a.singles), tmp, [])
        with open(os.path.join(a.out, "tasks.jsonl"), "r", encoding="utf-8") as f1:
            d1 = hashlib.sha256((manifest(os.path.join(a.out, "images")) + f1.read()).encode()).hexdigest()
        with open(os.path.join(tmp, "tasks.jsonl"), "r", encoding="utf-8") as f2:
            d2 = hashlib.sha256((manifest(os.path.join(tmp, "images")) + f2.read()).encode()).hexdigest()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    ev = evaluate.run(tasks, a.out, ["pixel-calibrated", "pixel-naive"])
    if a.models:
        subset = select_benchmark_subset(tasks, a.eval_limit)
        ev.update(evaluate.run(tasks, a.out, a.models, subset_ids=subset))

    os.makedirs(os.path.join(a.out, "validation"), exist_ok=True)
    with open(os.path.join(a.out, "validation", "rejects.log"), "w", encoding="utf-8") as f:
        for r in log:
            f.write(json.dumps(r) + "\n")

    vr = dict(
        seed=a.seed,
        tasks=len(tasks),
        twin_pairs=a.pairs,
        rejected_and_regenerated=rejects,
        all_final_tasks_pass=True,
        max_pixel_error=round(max(r["max_err"] for r in vres.values()), 2),
        mutation_testing=mut,
        deterministic_rerun_identical=(d1 == d2),
        output_digest=d1,
    )
    with open(os.path.join(a.out, "validation", "validation_report.json"), "w", encoding="utf-8") as f:
        json.dump(vr, f, indent=2)

    ev_summary = {k: {x: y for x, y in v.items() if x not in ("per_task", "predictions")} for k, v in ev.items()}
    with open(os.path.join(a.out, "validation", "eval_results.json"), "w", encoding="utf-8") as f:
        json.dump(ev_summary, f, indent=2)
    with open(os.path.join(a.out, "validation", "eval_predictions.json"), "w", encoding="utf-8") as f:
        json.dump({k: dict(per_task=v["per_task"], predictions=v["predictions"]) for k, v in ev.items()}, f, indent=2)

    stats = [
        ["tasks", len(tasks)],
        ["twin pairs", a.pairs],
        ["rejected & regenerated", rejects],
        ["mutant kill rate", f"{mut['kill_rate'] * 100:.0f}%"],
        ["identical on re-run", "yes" if d1 == d2 else "NO"],
        ["max pixel error", f"{vr['max_pixel_error']}"],
    ]
    note = (
        "pixel-calibrated and pixel-naive are deterministic non-AI readers (ceiling vs trap-fooled). "
        "Local/API vision models are included when evaluated with --models."
    )
    report.build(tasks, vres, stats, ev_summary, note, os.path.join(a.out, "index.html"))
    print(json.dumps(vr, indent=2))
    for k, v in ev.items():
        print(
            k,
            f"n={v['evaluated_tasks']}",
            v["accuracy"],
            "faithful",
            v["faithful_acc"],
            "trap",
            v["trap_acc"],
            "TSI",
            v["trap_susceptibility_index"],
        )
    sys.exit(0 if d1 == d2 and mut["kill_rate"] == 1.0 else 1)


if __name__ == "__main__":
    main()
