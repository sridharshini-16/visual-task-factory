"""Evaluation harness. Providers: pixel-calibrated (non-AI upper bound), pixel-naive (simulated trap-fooled reader,
NOT an AI model), anthropic:<model> (needs ANTHROPIC_API_KEY; optional)."""
import base64, json, os, re, urllib.request
from collections import defaultdict
from . import verify


def score(t, pred):
    if pred is None:
        return False
    if t["answer_type"] == "category":
        return str(pred).strip().lower() == t["answer"].lower()
    try:
        return abs(float(pred) - t["answer"]) <= t["tolerance"] + 1e-9
    except Exception:
        return False


def predict_pixels(t, img, naive):
    rec = verify.extract(img, t["calib"], naive=naive)
    if t["chart"] != "pie":
        rec = {k: [int(round(x)) for x in v] for k, v in rec.items()}
    p = verify.solve(t["question"], verify.with_values(t["spec"], rec))
    if isinstance(p, float):
        p = round(p, 1) if t["question"]["qtype"] in ("ratio", "share") else int(round(p))
    return p


def predict_anthropic(t, root, model):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY not set")
    b64 = base64.b64encode(open(os.path.join(root, t["image"]), "rb").read()).decode()
    body = dict(model=model, max_tokens=300, messages=[dict(role="user", content=[
        dict(type="image", source=dict(type="base64", media_type="image/png", data=b64)),
        dict(type="text", text=t["question"]["text"] + "\nEnd with a line 'ANSWER: <number or category only>'.")])])
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", json.dumps(body).encode(),
                                 {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    txt = json.load(urllib.request.urlopen(req, timeout=120))["content"][0]["text"]
    m = re.findall(r"ANSWER:\s*(.+)", txt)
    if not m:
        return None
    a = m[-1].strip().rstrip(".")
    return float(re.sub(r"[^0-9.\-]", "", a)) if t["answer_type"] == "number" and re.sub(r"[^0-9.\-]", "", a) else a


def run(tasks, root, providers):
    imgs = {t["id"]: verify.load(os.path.join(root, t["image"])) for t in tasks}
    out = {}
    for p in providers:
        rows = []
        for t in tasks:
            if p.startswith("pixel"):
                pred = predict_pixels(t, imgs[t["id"]], p == "pixel-naive")
            else:
                pred = predict_anthropic(t, root, p.split(":", 1)[1])
            rows.append(dict(id=t["id"], pred=pred, ok=score(t, pred)))
        by = {}
        for name, key in (("chart", lambda t: t["chart"]), ("qtype", lambda t: t["question"]["qtype"]), ("trap", lambda t: t["trap"])):
            d = defaultdict(list)
            for t, r in zip(tasks, rows):
                d[key(t)].append(r["ok"])
            by[name] = {k: round(sum(v) / len(v), 3) for k, v in sorted(d.items())}
        res = {r["id"]: r["ok"] for r in rows}
        fa = [res[t["id"]] for t in tasks if t["id"].endswith("a") and t["pair"]]
        tr = [res[t["id"]] for t in tasks if t["id"].endswith("b") and t["pair"]]
        out[p] = dict(accuracy=round(sum(res.values()) / len(res), 3), by=by,
                      faithful_acc=round(sum(fa) / len(fa), 3), trap_acc=round(sum(tr) / len(tr), 3),
                      trap_susceptibility_index=round(sum(fa) / len(fa) - sum(tr) / len(tr), 3), per_task=res)
    return out
