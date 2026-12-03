"""One command: python run.py [--seed 2026] [--pairs 20] [--singles 24] [--out output] [--models anthropic:<model>]"""
import argparse, hashlib, json, os, shutil, sys, tempfile
from vtf import pipeline, verify, evaluate, report

ap = argparse.ArgumentParser()
ap.add_argument("--seed", type=int, default=2026)
ap.add_argument("--pairs", type=int, default=20)
ap.add_argument("--singles", type=int, default=24)
ap.add_argument("--out", default="output")
ap.add_argument("--models", nargs="*", default=[], help="optional extra providers, e.g. anthropic:<model-id> (needs ANTHROPIC_API_KEY)")
a = ap.parse_args()


def manifest(root):
    h = hashlib.sha256()
    for dp, _, fs in sorted(os.walk(root)):
        for f in sorted(fs):
            h.update(f.encode()); h.update(open(os.path.join(dp, f), "rb").read())
    return h.hexdigest()


shutil.rmtree(a.out, ignore_errors=True)
log = []
tasks, rejects = pipeline.build(a.seed, (a.pairs, a.singles), a.out, log)
imgs = {t["id"]: verify.load(os.path.join(a.out, t["image"])) for t in tasks}
vres = {t["id"]: verify.verify_task(t, imgs[t["id"]]) for t in tasks}
assert all(r["ok"] for r in vres.values())
mut = verify.mutation_test(tasks, imgs, a.seed)
tmp = tempfile.mkdtemp()
pipeline.build(a.seed, (a.pairs, a.singles), tmp, [])
d1 = hashlib.sha256((manifest(os.path.join(a.out, "images")) + open(os.path.join(a.out, "tasks.jsonl")).read()).encode()).hexdigest()
d2 = hashlib.sha256((manifest(os.path.join(tmp, "images")) + open(os.path.join(tmp, "tasks.jsonl")).read()).encode()).hexdigest()
shutil.rmtree(tmp)
ev = evaluate.run(tasks, a.out, ["pixel-calibrated", "pixel-naive"] + a.models)
os.makedirs(os.path.join(a.out, "validation"), exist_ok=True)
with open(os.path.join(a.out, "validation", "rejects.log"), "w") as f:
    for r in log:
        f.write(json.dumps(r) + "\n")
vr = dict(seed=a.seed, tasks=len(tasks), twin_pairs=a.pairs, rejected_and_regenerated=rejects, all_final_tasks_pass=True,
          max_pixel_error=round(max(r["max_err"] for r in vres.values()), 2), mutation_testing=mut,
          deterministic_rerun_identical=d1 == d2, output_digest=d1)
json.dump(vr, open(os.path.join(a.out, "validation", "validation_report.json"), "w"), indent=2)
json.dump({k: {x: y for x, y in v.items() if x != "per_task"} for k, v in ev.items()}, open(os.path.join(a.out, "validation", "eval_results.json"), "w"), indent=2)
stats = [["tasks", len(tasks)], ["twin pairs", a.pairs], ["rejected & regenerated", rejects], ["mutant kill rate", f"{mut['kill_rate'] * 100:.0f}%"],
         ["identical on re-run", "yes" if d1 == d2 else "NO"], ["max pixel error", f"{vr['max_pixel_error']}"]]
note = ("pixel-calibrated and pixel-naive are deterministic non-AI readers: the first is the ceiling for how decidable the images are, "
        "the second simulates a viewer fooled by truncated or dual axes. AI-model rows appear only if run with --models.")
report.build(tasks, vres, stats, {k: {x: y for x, y in v.items() if x != "per_task"} for k, v in ev.items()}, note, os.path.join(a.out, "index.html"))
print(json.dumps(vr, indent=2))
for k, v in ev.items():
    print(k, v["accuracy"], "faithful", v["faithful_acc"], "trap", v["trap_acc"], "TSI", v["trap_susceptibility_index"])
sys.exit(0 if d1 == d2 and mut["kill_rate"] == 1.0 else 1)
