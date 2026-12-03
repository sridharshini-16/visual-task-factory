"""Automated verification & unit tests for Visual Task Factory: ChartTrap Twins."""
import copy
import json
import os
import tempfile

from vtf import analyzer, evaluate, gen, pipeline, report, verify


def _build_small(seed=101, pairs=5, singles=8):
    tmp = tempfile.mkdtemp(prefix="vtf_test_")
    log = []
    tasks, rejects = pipeline.build(seed, (pairs, singles), tmp, log)
    imgs = {t["id"]: verify.load(os.path.join(tmp, t["image"])) for t in tasks}
    return tmp, tasks, imgs, rejects


def test_determinism_same_seed():
    d1, t1, _, _ = _build_small(seed=777, pairs=5, singles=6)
    d2, t2, _, _ = _build_small(seed=777, pairs=5, singles=6)
    assert len(t1) == len(t2) == 16
    with open(os.path.join(d1, "tasks.jsonl"), "rb") as f1, open(os.path.join(d2, "tasks.jsonl"), "rb") as f2:
        assert f1.read() == f2.read()
    for t in t1:
        with open(os.path.join(d1, t["image"]), "rb") as i1, open(os.path.join(d2, t["image"]), "rb") as i2:
            assert i1.read() == i2.read()


def test_all_tasks_verified_and_calibrated_100_percent():
    tmp, tasks, imgs, _ = _build_small(seed=2026, pairs=10, singles=8)
    for t in tasks:
        res = verify.verify_task(t, imgs[t["id"]])
        assert res["ok"], f"{t['id']} failed verification: {res}"
    ev = evaluate.run(tasks, tmp, ["pixel-calibrated", "pixel-naive"])
    assert ev["pixel-calibrated"]["accuracy"] == 1.0
    assert ev["pixel-calibrated"]["trap_susceptibility_index"] == 0.0
    assert ev["pixel-naive"]["faithful_acc"] == 1.0
    assert ev["pixel-naive"]["trap_susceptibility_index"] >= 0.4


def test_inverted_axis_trap_present_and_verified():
    tmp, tasks, imgs, _ = _build_small(seed=2026, pairs=10, singles=0)
    inv = [t for t in tasks if t["trap"] == "inverted_axis"]
    assert len(inv) >= 2
    for t in inv:
        assert t["spec"]["axes"]["L"]["inverted"] is True
        assert verify.verify_task(t, imgs[t["id"]])["ok"]
        cal = evaluate.predict_pixels(t, imgs[t["id"]], naive=False)
        assert evaluate.score(t, cal)


def test_mutation_testing_kills_100_percent():
    _, tasks, imgs, _ = _build_small(seed=55, pairs=5, singles=6)
    mut = verify.mutation_test(tasks, imgs, seed=55)
    assert mut["kill_rate"] == 1.0
    assert mut["answer_killed"] == mut["answer_mutants"]
    assert mut["data_killed"] == mut["data_mutants"]


def test_parse_response_variants():
    t_num = {"answer_type": "number", "answer": 170, "tolerance": 0, "spec": {"cats": ["Mon", "Tue"]}}
    assert evaluate.parse_response(t_num, "Looking at the bar...\nANSWER: 170") == 170.0
    assert evaluate.parse_response(t_num, "ANSWER: 1,240 kWh") == 1240.0
    t_cat = {"answer_type": "category", "answer": "Anna Nagar", "tolerance": 0, "spec": {"cats": ["Adyar", "Anna Nagar", "Guindy"]}}
    assert evaluate.parse_response(t_cat, "The highest is Anna Nagar.\nANSWER: Anna Nagar") == "Anna Nagar"
    assert evaluate.parse_response(t_cat, "Anna Nagar has the largest bar.") == "Anna Nagar"


def test_static_html_report_renders():
    tmp, tasks, imgs, _ = _build_small(seed=99, pairs=5, singles=4)
    vres = {t["id"]: verify.verify_task(t, imgs[t["id"]]) for t in tasks}
    ev = evaluate.run(tasks, tmp, ["pixel-calibrated", "pixel-naive"])
    ev_s = {k: {x: y for x, y in v.items() if x not in ("per_task", "predictions")} for k, v in ev.items()}
    out_html = os.path.join(tmp, "index.html")
    report.build(tasks, vres, [["tasks", len(tasks)]], ev_s, "test note", out_html)
    html = open(out_html, encoding="utf-8").read()
    assert "#F6F8FC" in html and "ChartTrap Twins" in html and "pixel-calibrated" in html


def test_photo_analyzer_telemetry_and_report():
    tmp, tasks, _, _ = _build_small(seed=42, pairs=1, singles=1)
    img_path = os.path.join(tmp, tasks[0]["image"])
    telem = analyzer.compute_image_telemetry(img_path)
    assert telem["width"] == 800 and telem["height"] == 540
    assert telem["likely_chart_or_graphic"] is True
    assert len(telem["dominant_colors"]) == 5


def test_app_sample_toggle():
    import app
    opened, panel_upd, btn_upd = app.toggle_samples(False)
    assert opened is True and panel_upd["visible"] is True and "Hide" in btn_upd["value"]
    closed, panel_upd2, btn_upd2 = app.toggle_samples(True)
    assert closed is False and panel_upd2["visible"] is False and "Try Sample" in btn_upd2["value"]

