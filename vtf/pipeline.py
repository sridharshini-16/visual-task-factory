"""Dataset assembly: twin trap pairs + singles; every item verified, rejects logged with reasons."""
import json, os, random, copy
from . import gen, verify

PAIR_CHARTS = ["bar", "grouped", "line", "dual"]
SINGLES = [("bar", True), ("stacked", True), ("pie", True), ("grouped", False), ("line", False), ("pie", False), ("stacked", False), ("dual", False)]
KINDS = {
    "bar": ["lookup", "argmax", "argmin", "diff", "kth", "ratio", "total"],
    "grouped": ["lookup", "argmax", "argmin", "diff", "kth", "ratio"],
    "line": ["lookup", "argmax", "argmin", "diff", "kth", "largest_increase"],
    "dual": ["lookup", "argmax", "diff", "kth", "ratio", "largest_increase"],
    "stacked": ["lookup", "cat_total", "argmax_total", "diff", "argmax"],
    "pie": ["share", "argmax", "argmin", "kth", "ratio"],
}
TRAP_KINDS = {"bar": ["ratio", "diff", "lookup"], "grouped": ["ratio", "diff", "lookup"], "line": ["diff", "lookup"], "dual": ["ratio", "diff", "lookup"]}


def make_task(tid, spec, q, outdir, pair=None):
    path = os.path.join(outdir, "images", tid + ".png")
    calib = gen.render(spec, path)
    t = dict(id=tid, image=f"images/{tid}.png", chart=spec["chart"], trap=spec["trap"], pair=pair, question=q,
             answer=q["answer"], answer_type=q["answer_type"], tolerance=q["tolerance"], spec=spec, calib=calib)
    res = verify.verify_task(t, verify.load(path))
    return t, res


def build(seed, pairs, outdir, log):
    os.makedirs(os.path.join(outdir, "images"), exist_ok=True)
    rng = random.Random(seed)
    tasks, seen, rejects = [], set(), 0

    def attempt(fn):
        nonlocal rejects
        for _ in range(60):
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
        ch = PAIR_CHARTS[i % 4]

        def fn():
            spec = gen.build_spec(rng, ch, False)
            q = gen.make_question(rng, spec, TRAP_KINDS[ch])
            if q is None or gen.spec_hash(spec, q) in hashes:
                return None
            hashes.add(gen.spec_hash(spec, q))
            a = make_task(f"P{i + 1:03d}a", spec, q, outdir, f"P{i + 1:03d}")
            b = make_task(f"P{i + 1:03d}b", gen.make_trap(spec), copy.deepcopy(q), outdir, f"P{i + 1:03d}")
            return [a, b]
        tasks += attempt(fn)
    for i in range(pairs[1]):
        ch, lab = SINGLES[i % len(SINGLES)]

        def fn():
            spec = gen.build_spec(rng, ch, lab)
            q = gen.make_question(rng, spec, KINDS[ch])
            if q is None or gen.spec_hash(spec, q) in hashes:
                return None
            hashes.add(gen.spec_hash(spec, q))
            return [make_task(f"S{i + 1:03d}", spec, q, outdir)]
        tasks += attempt(fn)
    with open(os.path.join(outdir, "tasks.jsonl"), "w") as f:
        for t in tasks:
            f.write(json.dumps(t, sort_keys=True) + "\n")
    return tasks, rejects
