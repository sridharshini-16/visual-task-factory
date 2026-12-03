"""Dataset assembly: twin trap pairs + singles; every item verified, rejects logged with reasons."""
import copy
import json
import os
import random
from . import gen, verify

PAIR_CHARTS = ["bar", "grouped", "line", "dual", "line"]
SINGLES = [
    ("bar", True),
    ("stacked", True),
    ("pie", True),
    ("grouped", False),
    ("line", False),
    ("pie", False),
    ("stacked", False),
    ("dual", False),
]
KINDS = {
    "bar": ["lookup", "argmax", "argmin", "diff", "kth", "ratio", "total"],
    "grouped": ["lookup", "argmax", "argmin", "diff", "kth", "ratio"],
    "line": ["lookup", "argmax", "argmin", "diff", "kth", "largest_increase"],
    "dual": ["lookup", "argmax", "diff", "kth", "ratio", "largest_increase"],
    "stacked": ["lookup", "cat_total", "argmax_total", "diff", "argmax"],
    "pie": ["share", "argmax", "argmin", "kth", "ratio"],
}
TRAP_KINDS = {
    "bar": ["ratio", "diff", "lookup"],
    "grouped": ["ratio", "diff", "lookup"],
    "line": ["diff", "lookup"],
    "dual": ["ratio", "diff", "lookup"],
}
INVERTED_KINDS = ["argmax", "argmin", "lookup", "diff"]


def _distortion_factor(spec, q):
    """Quantify visual ratio/magnitude distortion caused by truncated or inverted axes."""
    if spec["trap"] == "none":
        return 1.0
    if spec["trap"] == "inverted_axis":
        return -1.0
    s_name = q.get("series")
    s = next((x for x in spec["series"] if x["name"] == s_name), spec["series"][0])
    ax = spec["axes"][s["axis"]]
    if q["qtype"] == "ratio":
        v1 = s["values"][spec["cats"].index(q["cat"])]
        v2 = s["values"][spec["cats"].index(q["cat2"])]
        true_r = v1 / v2
        vis_r = (v1 - ax["ymin"]) / max(1e-6, (v2 - ax["ymin"]))
        return round(vis_r / true_r, 2)
    if q["qtype"] in ("lookup", "diff"):
        v = s["values"][spec["cats"].index(q["cat"])]
        true_h = v / ax["ymax"]
        vis_h = (v - ax["ymin"]) / (ax["ymax"] - ax["ymin"])
        return round(true_h / max(1e-6, vis_h), 2)
    return 1.0


def make_task(tid, spec, q, outdir, pair=None):
    path = os.path.join(outdir, "images", tid + ".png")
    calib = gen.render(spec, path)
    t = dict(
        id=tid,
        image=f"images/{tid}.png",
        chart=spec["chart"],
        trap=spec["trap"],
        pair=pair,
        distortion_factor=_distortion_factor(spec, q),
        question=q,
        answer=q["answer"],
        answer_type=q["answer_type"],
        tolerance=q["tolerance"],
        spec=spec,
        calib=calib,
    )
    res = verify.verify_task(t, verify.load(path))
    return t, res


def build(seed, pairs, outdir, log):
    os.makedirs(os.path.join(outdir, "images"), exist_ok=True)
    rng = random.Random(seed)
    tasks, seen, rejects = [], set(), 0

    def attempt(fn):
        nonlocal rejects
        for _ in range(80):
            out = fn()
            if out is None:
                continue
            if all(r["ok"] for _, r in out) and out[0][0]["id"] not in seen:
                return [t for t, _ in out]
            for t, r in out:
                if not r["ok"]:
                    rejects += 1
                    log.append(dict(id=t["id"], reasons=r["reasons"]))
        raise RuntimeError("could not generate valid item")

    hashes = set()
    for i in range(pairs[0]):
        slot = i % len(PAIR_CHARTS)
        ch = PAIR_CHARTS[slot]
        trap_kind = "inverted_axis" if (ch == "line" and slot == 4) else None

        def fn(ch=ch, trap_kind=trap_kind, idx=i):
            spec = gen.build_spec(rng, ch, False)
            kinds = INVERTED_KINDS if trap_kind == "inverted_axis" else TRAP_KINDS[ch]
            q = gen.make_question(rng, spec, kinds)
            if q is None or gen.spec_hash(spec, q) in hashes:
                return None
            hashes.add(gen.spec_hash(spec, q))
            a = make_task(f"P{idx + 1:03d}a", spec, q, outdir, f"P{idx + 1:03d}")
            b = make_task(f"P{idx + 1:03d}b", gen.make_trap(spec, trap_kind), copy.deepcopy(q), outdir, f"P{idx + 1:03d}")
            return [a, b]

        tasks += attempt(fn)

    for i in range(pairs[1]):
        ch, lab = SINGLES[i % len(SINGLES)]

        def fn_s(ch=ch, lab=lab, idx=i):
            spec = gen.build_spec(rng, ch, lab)
            q = gen.make_question(rng, spec, KINDS[ch])
            if q is None or gen.spec_hash(spec, q) in hashes:
                return None
            hashes.add(gen.spec_hash(spec, q))
            return [make_task(f"S{idx + 1:03d}", spec, q, outdir)]

        tasks += attempt(fn_s)

    with open(os.path.join(outdir, "tasks.jsonl"), "w", encoding="utf-8") as f:
        for t in tasks:
            f.write(json.dumps(t, sort_keys=True) + "\n")
    return tasks, rejects
