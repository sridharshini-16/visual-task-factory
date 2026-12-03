"""Independent, AI-free verification: schema, answer recomputation, pixel round-trip, mutation testing."""
import copy, random
import numpy as np
from PIL import Image

REQ = ["id", "image", "chart", "trap", "question", "answer", "answer_type", "tolerance", "spec", "calib"]


def load(path):
    return np.array(Image.open(path).convert("RGB"))


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)])


def solve(q, spec):
    """Pure-python answer recomputation (independent of gen.make_question)."""
    S = {s["name"]: s["values"] for s in spec["series"]}
    cats, t = spec["cats"], q["qtype"]
    v = S.get(q.get("series"))
    if t == "lookup": return v[cats.index(q["cat"])]
    if t == "argmax": return cats[max(range(len(v)), key=v.__getitem__)]
    if t == "argmin": return cats[min(range(len(v)), key=v.__getitem__)]
    if t == "kth": return cats[sorted(range(len(v)), key=lambda i: -v[i])[q["k"] - 1]]
    if t == "diff": return v[cats.index(q["cat"])] - v[cats.index(q["cat2"])]
    if t == "ratio": return round(v[cats.index(q["cat"])] / v[cats.index(q["cat2"])], 1)
    if t == "total": return sum(v)
    if t == "share": return round(100 * v[cats.index(q["cat"])] / sum(v), 1)
    if t == "largest_increase":
        d = [v[i + 1] - v[i] for i in range(len(v) - 1)]
        return cats[d.index(max(d)) + 1]
    tot = [sum(s["values"][i] for s in spec["series"]) for i in range(len(cats))]
    if t == "cat_total": return tot[cats.index(q["cat"])]
    if t == "argmax_total": return cats[tot.index(max(tot))]
    raise ValueError(t)


def slope(c):
    return (c["v1"] - c["v0"]) / (c["y0"] - c["y1"])


def extract(img, calib, naive=False):
    """Recover chart data from pixels only. naive=True mimics a trap-fooled reader (assumes the axis starts at zero)."""
    out = {}
    if calib["series"][0]["kind"] == "pie":
        c = calib["series"][0]
        cnt = np.array([(img == rgb(h)).all(2).sum() for h in c["colors"]], float)
        return {c["name"]: list(100 * cnt / cnt.sum())}
    top, bot = calib["rows"]
    for s in calib["series"]:
        ax = calib["axes"][s["axis"]]
        sl = slope(ax)
        base = 0 if naive else ax["v0"]
        if naive:
            sl = ax["v1"] / (ax["y0"] - ax["y1"])
        vals = []
        for xc in s["xpix"]:
            rows = np.nonzero((img[top:bot, xc] == rgb(s["color"])).all(1))[0] + top
            if len(rows) == 0:
                vals.append(float("nan")); continue
            r0, r1 = rows.min(), rows.max() + 1
            if s["kind"] == "line":
                vals.append(base + (ax["y0"] - (r0 + r1) / 2) * sl)
            elif s["stacked"]:
                vals.append((r1 - r0) * sl)
            else:
                vals.append(base + (ax["y0"] - r0) * sl)
        out[s["name"]] = vals
    return out


def with_values(spec, rec):
    s2 = copy.deepcopy(spec)
    for s in s2["series"]:
        s["values"] = rec[s["name"]]
    return s2


def pixel_check(task, img):
    """Returns (ok, max_err). err in pixels (pp for pie)."""
    rec = extract(img, task["calib"])
    worst = 0.0
    for s in task["spec"]["series"]:
        r = np.array(rec[s["name"]])
        v = np.array(s["values"], float)
        if task["chart"] == "pie":
            err = np.abs(r - 100 * v / v.sum())
        else:
            ax = task["calib"]["axes"][s["axis"]]
            err = np.abs(r - v) / abs(slope(ax))
        worst = max(worst, float(np.nanmax(err)) if not np.isnan(err).any() else 99.0)
    return worst <= (1.0 if task["chart"] == "pie" else 2.0), worst


def num_ok(a, b, tol):
    return abs(a - b) <= tol + 1e-9


def verify_task(task, img, skip=()):
    q, spec, res = task["question"], task["spec"], dict(reasons=[])
    res["schema"] = all(k in task for k in REQ) and task["answer_type"] in ("number", "category") and task["tolerance"] >= 0
    if not res["schema"]: res["reasons"].append("schema")
    ans = task["answer"]
    try:
        re = solve(q, spec)
        res["recompute"] = (re == ans) if isinstance(ans, str) else num_ok(re, ans, 1e-6)
    except Exception:
        res["recompute"] = False
    if not res["recompute"]: res["reasons"].append("recompute_mismatch")
    res["pixel"], res["max_err"] = pixel_check(task, img)
    if not res["pixel"]: res["reasons"].append(f"pixel_roundtrip_err={res['max_err']:.1f}")
    # decidability: the answer read back from the image alone must match
    rec = solve(q, with_values(spec, extract(img, task["calib"])))
    if isinstance(ans, str):
        res["decidable"] = rec == ans
    else:
        res["decidable"] = True if (spec["labeled"] or task["chart"] == "stacked" and False) else num_ok(rec, ans, task["tolerance"])
    if not res["decidable"]: res["reasons"].append("answer_not_decidable_from_image")
    res["ok"] = res["schema"] and res["recompute"] and res["pixel"] and res["decidable"]
    return res


def mutation_test(tasks, imgs, seed=0):
    """Answer mutants must fail recompute; data mutants (image unchanged) must fail the pixel check."""
    rng = random.Random(seed)
    a_tot = a_kill = d_tot = d_kill = 0
    for t in tasks:
        img = imgs[t["id"]]
        m = copy.deepcopy(t)
        if t["answer_type"] == "category":
            m["answer"] = rng.choice([c for c in t["spec"]["cats"] if c != t["answer"]])
        else:
            m["answer"] = t["answer"] + max(1.0, abs(t["answer"]) * 0.1)
        a_tot += 1
        a_kill += not verify_task(m, img)["recompute"]
        m = copy.deepcopy(t)
        s = rng.choice(m["spec"]["series"])
        i = rng.randrange(len(s["values"]))
        s["values"][i] += 4 * m["spec"]["axes"][s["axis"]]["step"]
        d_tot += 1
        d_kill += not pixel_check(m, img)[0]
    return dict(answer_mutants=a_tot, answer_killed=a_kill, data_mutants=d_tot, data_killed=d_kill,
                kill_rate=round((a_kill + d_kill) / (a_tot + d_tot), 4))
