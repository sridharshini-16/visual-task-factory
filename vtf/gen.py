"""Seeded generator: spec -> rendered PNG + calibration + question + exact answer."""
import copy
import hashlib
import json
import os
import tempfile
import numpy as np
os.environ.setdefault("MPLCONFIGDIR", os.path.join(tempfile.gettempdir(), "vtf_mpl"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

W, H, DPI = 800, 540, 100
BG, GRID, INK = "#FEF3E2", "#E6C9A8", "#3D2817"
COLORS = ["#7A5A3A", "#2E6F95", "#C8553D", "#5B8E55", "#8E5BA0", "#D4A017", "#3FA7A0", "#A0A0A0"]

THEMES = [
    dict(
        name="Clinic visits by weekday",
        cats=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
        unit="patients",
        series=["Adults", "Children", "Seniors"],
        lo=40,
        hi=220,
        line=("Avg wait", "min"),
        line_range=(15, 75),
    ),
    dict(
        name="Monthly electricity use",
        cats=["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul"],
        unit="kWh",
        series=["Home A", "Home B", "Home C"],
        lo=60,
        hi=300,
        line=("Peak load", "%"),
        line_range=(20, 95),
    ),
    dict(
        name="Warehouse shipments by region",
        cats=["North", "South", "East", "West", "Central", "Coastal"],
        unit="crates",
        series=["2023", "2024", "2025"],
        lo=50,
        hi=290,
        line=("Delay rate", "%"),
        line_range=(10, 85),
    ),
    dict(
        name="Rainfall by month",
        cats=["Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        unit="mm",
        series=["Station X", "Station Y", "Station Z"],
        lo=30,
        hi=270,
        line=("Humidity", "%"),
        line_range=(35, 95),
    ),
    dict(
        name="Store sales by branch",
        cats=["Adyar", "T Nagar", "Anna Nagar", "Velachery", "Tambaram", "Guindy"],
        unit="units",
        series=["Q1", "Q2", "Q3"],
        lo=60,
        hi=300,
        line=("Return rate", "%"),
        line_range=(10, 70),
    ),
]
ORD = {2: "second", 3: "third"}


def pick(rng, n, lo, hi, steps=16):
    step = max(2, (hi - lo) // (steps - 1))
    pool = [lo + step * i for i in range(steps)]
    return rng.sample(pool, n), step


def build_spec(rng, chart, labeled):
    th = rng.choice(THEMES)
    nc = 5 if chart == "pie" else rng.choice([5, 6])
    cats = th["cats"][:nc]
    spec = dict(chart=chart, trap="none", title=th["name"], cats=cats, labeled=labeled, series=[], axes={})
    lo, hi = th["lo"], th["hi"]
    if chart == "stacked":
        # Keep stacked totals <= 350 so 1 px <= 1 data unit on the 362 px tall plot area.
        for j in range(3):
            v, step = pick(rng, nc, 30, 105)
            spec["series"].append(dict(name=th["series"][j], values=v, axis="L", kind="bar", unit=th["unit"]))
        tot = max(sum(s["values"][i] for s in spec["series"]) for i in range(nc))
        spec["axes"]["L"] = dict(ymin=0, ymax=(tot // 10 + 2) * 10, lo=30, step=step, inverted=False)
        return spec

    ns = {"bar": 1, "line": rng.choice([1, 2]), "grouped": rng.choice([2, 3]), "dual": 1, "pie": 1}[chart]
    for j in range(ns):
        v, step = pick(rng, nc, lo, hi)
        name = th["name"].split(" by")[0] if ns == 1 else th["series"][j]
        spec["series"].append(dict(name=name, values=v, axis="L", kind="line" if chart == "line" else "bar", unit=th["unit"]))
    spec["axes"]["L"] = dict(ymin=0, ymax=lo + step * 16, lo=lo, step=step, inverted=False)
    if chart == "dual":
        l_lo, l_hi = th["line_range"]
        v, s2 = pick(rng, nc, l_lo, l_hi)
        spec["series"].append(dict(name=th["line"][0], values=v, axis="R", kind="line", unit=th["line"][1]))
        spec["axes"]["R"] = dict(ymin=0, ymax=l_lo + s2 * 16, lo=l_lo, step=s2, inverted=False)
    return spec


def make_trap(spec, trap_kind=None):
    """Create a counterfactual trap twin sharing the exact same data and question."""
    s = copy.deepcopy(spec)
    if trap_kind == "inverted_axis" and s["chart"] == "line":
        s["axes"]["L"]["inverted"] = True
        s["trap"] = "inverted_axis"
        return s
    key = "R" if s["chart"] == "dual" else "L"
    a = s["axes"][key]
    a["ymin"] = max(1, a["lo"] - a["step"])
    s["trap"] = "dual_axis_truncated" if s["chart"] == "dual" else "truncated_axis"
    return s


def _has_text_overlap(renderer, texts):
    if len(texts) < 2:
        return False
    boxes = [t.get_window_extent(renderer=renderer) for t in texts]
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            if boxes[i].overlaps(boxes[j]):
                return True
    return False


def render(spec, path):
    """Render PNG deterministically; return calibration used by the independent pixel extractor."""
    fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI, facecolor=BG)
    fig.text(0.5, 0.945, spec["title"], ha="center", color=INK, fontsize=14, weight="bold")
    n, ch, S = len(spec["cats"]), spec["chart"], spec["series"]
    calib = dict(series=[], axes={}, text_overlap=False)

    if ch == "pie":
        ax = fig.add_axes([0.18, 0.08, 0.64, 0.78])
        v = S[0]["values"]
        tot = sum(v)
        lbl = [f"{c} {100 * x / tot:.1f}%" if spec["labeled"] else c for c, x in zip(spec["cats"], v)]
        _, texts = ax.pie(
            v,
            colors=COLORS[:n],
            labels=lbl,
            startangle=90,
            counterclock=False,
            wedgeprops=dict(linewidth=0, antialiased=False),
            textprops=dict(color=INK, fontsize=10),
        )
        ax.set_aspect("equal")
        fig.canvas.draw()
        calib["text_overlap"] = _has_text_overlap(fig.canvas.get_renderer(), texts)
        calib["series"] = [dict(name=S[0]["name"], colors=COLORS[:n], kind="pie")]
        fig.savefig(path, dpi=DPI, facecolor=BG, metadata={"Software": None})
        plt.close(fig)
        return calib

    ax = fig.add_axes([0.10, 0.21, 0.78, 0.67], facecolor=BG)
    x = np.arange(n)
    ax.set_xlim(-0.6, n - 0.4)
    ax.set_xticks(x)
    ax.set_xticklabels(spec["cats"], color=INK, fontsize=10)
    axes = {"L": ax}
    if ch == "dual":
        axes["R"] = ax.twinx()

    for k, a in axes.items():
        a.set_ylim(spec["axes"][k]["ymin"], spec["axes"][k]["ymax"])
        if spec["axes"][k].get("inverted"):
            a.invert_yaxis()
        a.tick_params(colors=INK)
        for sp in a.spines.values():
            sp.set_color(INK)

    ax.grid(axis="y", color=GRID)
    ax.set_axisbelow(True)
    ax.set_ylabel(S[0]["unit"], color=INK)
    if ch == "dual":
        axes["R"].set_ylabel(S[1]["unit"], color=INK)

    nb = sum(1 for s in S if s["kind"] == "bar")
    bottom = np.zeros(n)
    handles = []
    label_texts = []
    for j, s in enumerate(S):
        col = COLORS[j]
        a = axes[s["axis"]]
        v = np.array(s["values"], float)
        if s["kind"] == "line":
            h, = a.plot(x, v, color=col, marker="s", ms=9, lw=2.5, antialiased=False, label=s["name"], zorder=5)
            offs = np.zeros(n)
        else:
            if ch == "stacked":
                w, offs = 0.6, np.zeros(n)
                r = ax.bar(x, v, w, bottom=bottom, color=col, linewidth=0, antialiased=False, label=s["name"])
                if spec["labeled"]:
                    label_texts.extend(
                        ax.bar_label(r, labels=[f"{int(t)}" for t in v], label_type="center", color="white", fontsize=8)
                    )
                bottom = bottom + v
            else:
                w = 0.7 / nb if ch == "grouped" else 0.6
                offs = np.full(n, (j - (nb - 1) / 2) * w if ch == "grouped" else 0.0)
                r = a.bar(x + offs, v, w, color=col, linewidth=0, antialiased=False, label=s["name"])
                if spec["labeled"]:
                    label_texts.extend(a.bar_label(r, fmt="%d", color=INK, fontsize=8, padding=2))
            h = r
        handles.append(h)
        calib["series"].append(
            dict(name=s["name"], color=col, kind=s["kind"], axis=s["axis"], stacked=(ch == "stacked"), _x=(x + offs), _a=s["axis"])
        )

    if len(S) > 1:
        fig.legend(handles, [s["name"] for s in S], loc="lower center", ncol=len(S), frameon=False, labelcolor=INK)

    fig.canvas.draw()
    calib["text_overlap"] = _has_text_overlap(fig.canvas.get_renderer(), label_texts)
    for c in calib["series"]:
        a = axes[c.pop("_a")]
        c["xpix"] = [int(round(a.transData.transform((xx, 0))[0])) for xx in c.pop("_x")]
    for k, a in axes.items():
        y0 = H - a.transData.transform((0, spec["axes"][k]["ymin"]))[1]
        y1 = H - a.transData.transform((0, spec["axes"][k]["ymax"]))[1]
        calib["axes"][k] = dict(
            y0=float(y0),
            v0=spec["axes"][k]["ymin"],
            y1=float(y1),
            v1=spec["axes"][k]["ymax"],
            inverted=bool(spec["axes"][k].get("inverted", False)),
        )
    calib["rows"] = [int(round(H - ax.bbox.y1)), int(round(H - ax.bbox.y0))]
    fig.savefig(path, dpi=DPI, facecolor=BG, metadata={"Software": None})
    plt.close(fig)
    return calib


def make_question(rng, spec, kinds):
    ch, cats, S = spec["chart"], spec["cats"], spec["series"]
    qt = rng.choice(kinds)
    s = None if (ch == "stacked" and qt in ("cat_total", "argmax_total")) else rng.choice(S)
    lab = spec["labeled"]
    top = spec["axes"]["L"]["ymax"] if s is None or s["axis"] == "L" else spec["axes"]["R"]["ymax"]
    q = dict(qtype=qt, series=s["name"] if s else None, unit=s["unit"] if s else S[0]["unit"], tolerance=0.0)
    v = list(s["values"]) if s else None
    order = sorted(range(len(cats)), key=lambda i: -v[i]) if v else None

    if qt == "lookup":
        c = rng.choice(cats)
        q.update(
            cat=c,
            text=f"What is the value of {s['name']} for {c}? (in {q['unit']})",
            answer=v[cats.index(c)],
            tolerance=0 if lab else round(0.03 * top, 2),
        )
    elif qt in ("argmax", "argmin"):
        i = order[0] if qt == "argmax" else order[-1]
        q.update(text=f"Which category has the {'highest' if qt == 'argmax' else 'lowest'} {s['name']}?", answer=cats[i])
    elif qt == "kth":
        k = rng.choice([2, 3])
        q.update(k=k, text=f"Which category has the {ORD[k]} highest {s['name']}?", answer=cats[order[k - 1]])
    elif qt in ("diff", "ratio"):
        i, j = sorted(rng.sample(range(len(cats)), 2), key=lambda t: -v[t])
        q.update(cat=cats[i], cat2=cats[j])
        if qt == "diff":
            q.update(
                text=f"How much higher is {s['name']} in {cats[i]} than in {cats[j]}? (in {q['unit']})",
                answer=v[i] - v[j],
                tolerance=0 if lab else round(0.05 * top, 2),
            )
        else:
            a = round(v[i] / v[j], 1)
            q.update(
                text=f"How many times larger is {s['name']} in {cats[i]} than in {cats[j]}? Round to 1 decimal.",
                answer=a,
                tolerance=0.05 if lab else round(0.12 * a, 2),
                unit="x",
            )
    elif qt == "total":
        q.update(
            text=f"What is the total of {s['name']} across all categories? (in {q['unit']})",
            answer=sum(v),
            tolerance=0 if lab else round(0.04 * sum(v), 2),
        )
    elif qt == "largest_increase":
        inc = [v[i + 1] - v[i] for i in range(len(v) - 1)]
        srt = sorted(inc, reverse=True)
        if srt[0] - srt[1] < spec["axes"][s["axis"]]["step"]:
            return None
        q.update(
            text=f"Between which two consecutive categories did {s['name']} rise the most? Answer with the later one.",
            answer=cats[inc.index(srt[0]) + 1],
        )
    elif qt == "cat_total":
        c = rng.choice(cats)
        a = sum(t["values"][cats.index(c)] for t in S)
        q.update(
            cat=c,
            text=f"What is the combined total for {c} across all series? (in {q['unit']})",
            answer=a,
            tolerance=0 if lab else round(0.04 * a, 2),
        )
    elif qt == "argmax_total":
        tt = [sum(t["values"][i] for t in S) for i in range(len(cats))]
        srt = sorted(tt, reverse=True)
        if srt[0] == srt[1]:
            return None
        q.update(text="Which category has the largest combined total across all series?", answer=cats[tt.index(srt[0])])
    elif qt == "share":
        c = rng.choice(cats)
        a = round(100 * v[cats.index(c)] / sum(v), 1)
        q.update(
            cat=c,
            text=f"What percentage of the total does {c} represent? Round to 1 decimal.",
            answer=a,
            tolerance=0.1 if lab else 2.0,
            unit="%",
        )
    q["answer_type"] = "category" if isinstance(q["answer"], str) else "number"
    return q


def spec_hash(spec, q):
    return hashlib.sha1(json.dumps([spec["chart"], spec["cats"], [s["values"] for s in spec["series"]], q["text"]]).encode()).hexdigest()
