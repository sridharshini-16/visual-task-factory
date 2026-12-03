"""Evaluation harness for deterministic baselines and local/API vision models."""
import base64
import json
import os
import re
import urllib.request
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


def parse_response(t, txt):
    """Extract clean numeric or category answer from free-form VLM output."""
    if not txt:
        return None
    m = re.findall(r"ANSWER:\s*(.+)", txt, flags=re.IGNORECASE)
    cand = m[-1].strip().rstrip(".").strip("*`\"' ") if m else txt.strip().splitlines()[-1].strip().rstrip(".")
    if t["answer_type"] == "category":
        cats = t["spec"]["cats"]
        for c in cats:
            if cand.lower() == c.lower():
                return c
        hits = [c for c in cats if re.search(rf"\b{re.escape(c)}\b", cand, flags=re.IGNORECASE)]
        if len(hits) == 1:
            return hits[0]
        all_hits = [c for c in cats if re.search(rf"\b{re.escape(c)}\b", txt, flags=re.IGNORECASE)]
        if len(set(all_hits)) == 1:
            return all_hits[0]
        return cand
    cleaned = cand.replace(",", "")
    nums = re.findall(r"-?\d+(?:\.\d+)?", cleaned)
    if not nums:
        nums = re.findall(r"-?\d+(?:\.\d+)?", txt.replace(",", ""))
    return float(nums[-1]) if nums else None


def predict_pixels(t, img, naive):
    rec = verify.extract(img, t["calib"], naive=naive)
    if any(x != x for v in rec.values() for x in v):
        return None
    if t["chart"] != "pie":
        rec = {k: [int(round(x)) for x in v] for k, v in rec.items()}
    p = verify.solve(t["question"], verify.with_values(t["spec"], rec))
    if isinstance(p, float):
        p = round(p, 1) if t["question"]["qtype"] in ("ratio", "share") else int(round(p))
    return p


def _prompt(t):
    if t["answer_type"] == "category":
        opts = ", ".join(t["spec"]["cats"])
        fmt = f"Choose exactly one category from [{opts}]. Be concise and end with: ANSWER: <category>"
    else:
        fmt = "Read the chart axes and baseline carefully. Be concise and end with: ANSWER: <number>"
    return f"{t['question']['text']}\n{fmt}"


def predict_ollama(t, root, model, think=False):
    host = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
    with open(os.path.join(root, t["image"]), "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    body = {
        "model": model,
        "stream": False,
        "think": think,
        "options": {"temperature": 0, "num_predict": 1000 if think else 256},
        "messages": [{"role": "user", "content": _prompt(t), "images": [b64]}],
    }
    req = urllib.request.Request(
        f"{host}/api/chat",
        json.dumps(body).encode(),
        {"Content-Type": "application/json"},
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    res = json.loads(opener.open(req, timeout=180).read().decode())
    txt = res.get("message", {}).get("content", "")
    return parse_response(t, txt), txt


def predict_anthropic(t, root, model):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY not set")
    with open(os.path.join(root, t["image"]), "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    body = dict(
        model=model,
        max_tokens=300,
        messages=[
            dict(
                role="user",
                content=[
                    dict(type="image", source=dict(type="base64", media_type="image/png", data=b64)),
                    dict(type="text", text=_prompt(t)),
                ],
            )
        ],
    )
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        json.dumps(body).encode(),
        {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
    )
    txt = json.load(urllib.request.urlopen(req, timeout=120))["content"][0]["text"]
    return parse_response(t, txt), txt


def predict_openai(t, root, model):
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("OPENAI_API_KEY not set")
    with open(os.path.join(root, t["image"]), "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    body = {
        "model": model,
        "max_tokens": 300,
        "temperature": 0,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": _prompt(t)},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                ],
            }
        ],
    }
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        json.dumps(body).encode(),
        {"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    txt = json.load(urllib.request.urlopen(req, timeout=120))["choices"][0]["message"]["content"]
    return parse_response(t, txt), txt


def summarize(tasks, rows):
    by = {}
    for name, key in (
        ("chart", lambda t: t["chart"]),
        ("qtype", lambda t: t["question"]["qtype"]),
        ("trap", lambda t: t["trap"]),
    ):
        d = defaultdict(list)
        for t, r in zip(tasks, rows):
            d[key(t)].append(r["ok"])
        by[name] = {k: round(sum(v) / len(v), 3) for k, v in sorted(d.items())}

    res = {r["id"]: r["ok"] for r in rows}
    preds = {r["id"]: r["pred"] for r in rows}
    fa = [res[t["id"]] for t in tasks if t["id"].endswith("a") and t["pair"]]
    tr = [res[t["id"]] for t in tasks if t["id"].endswith("b") and t["pair"]]
    fa_acc = round(sum(fa) / len(fa), 3) if fa else 0.0
    tr_acc = round(sum(tr) / len(tr), 3) if tr else 0.0
    return dict(
        evaluated_tasks=len(tasks),
        accuracy=round(sum(res.values()) / len(res), 3),
        by=by,
        faithful_acc=fa_acc,
        trap_acc=tr_acc,
        trap_susceptibility_index=round(fa_acc - tr_acc, 3),
        per_task=res,
        predictions=preds,
    )


def run(tasks, root, providers, subset_ids=None):
    eval_tasks = [t for t in tasks if subset_ids is None or t["id"] in subset_ids]
    imgs = {t["id"]: verify.load(os.path.join(root, t["image"])) for t in eval_tasks}
    out = {}
    for p in providers:
        rows = []
        for idx, t in enumerate(eval_tasks, 1):
            if p.startswith("pixel"):
                pred = predict_pixels(t, imgs[t["id"]], p == "pixel-naive")
            elif p.startswith("ollama-think:"):
                pred, _ = predict_ollama(t, root, p.split(":", 1)[1], think=True)
            elif p.startswith("ollama:"):
                pred, _ = predict_ollama(t, root, p.split(":", 1)[1], think=False)
            elif p.startswith("anthropic:"):
                pred, _ = predict_anthropic(t, root, p.split(":", 1)[1])
            elif p.startswith("openai:"):
                pred, _ = predict_openai(t, root, p.split(":", 1)[1])
            else:
                raise ValueError(f"Unknown provider: {p}")
            ok = score(t, pred)
            if not p.startswith("pixel"):
                print(f"[{p}] {idx}/{len(eval_tasks)} {t['id']} ({t['chart']}/{t['trap']}) pred={pred} gt={t['answer']} -> {'PASS' if ok else 'FAIL'}", flush=True)
            rows.append(dict(id=t["id"], pred=pred, ok=ok))
        out[p] = summarize(eval_tasks, rows)
    return out
