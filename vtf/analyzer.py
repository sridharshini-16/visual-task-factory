"""Reusable image & chart visual analyzer (pixel telemetry + local Ollama VLM)."""
import base64
import json
import os
import tempfile
import time
import urllib.request
from collections import Counter

import numpy as np
from PIL import Image


def compute_image_telemetry(image_path: str) -> dict:
    """Compute deterministic image dimensions, dominant palette, and chart-likeness metrics."""
    file_kb = round(os.path.getsize(image_path) / 1024.0, 1)
    with Image.open(image_path) as im:
        fmt = im.format or os.path.splitext(image_path)[1].lstrip(".").upper() or "IMAGE"
        rgb = im.convert("RGB")
        w, h = rgb.size
        small = rgb.resize((160, max(1, int(160 * h / max(1, w)))), Image.Resampling.BILINEAR)
        arr = np.asarray(small, dtype=np.uint8)

    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    mean_brightness = round(float(lum.mean()), 1)
    rms_contrast = round(float(lum.std()), 1)

    # Quantize to 16-level bins per channel to summarize dominant colors & flatness.
    q = (arr // 16) * 16 + 8
    pixels = [tuple(int(c) for c in px) for px in q.reshape(-1, 3)]
    counts = Counter(pixels)
    total_px = len(pixels)
    top5 = counts.most_common(5)
    top5_share = round(sum(c for _, c in top5) / max(1, total_px) * 100.0, 1)
    palette = [f"#{r:02X}{g:02X}{b:02X}" for (r, g, b), _ in top5]

    return {
        "format": fmt,
        "width": w,
        "height": h,
        "aspect_ratio": round(w / max(1, h), 2),
        "file_kb": file_kb,
        "mean_brightness": mean_brightness,
        "rms_contrast": rms_contrast,
        "top5_color_coverage_pct": top5_share,
        "dominant_colors": palette,
        "likely_chart_or_graphic": top5_share >= 55.0,
    }


def _ollama_analyze(image_path: str, question: str, model: str) -> tuple[str, float]:
    host = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()

    q_part = (
        f"\n5. **Direct Answer to User Question ('{question.strip()}')**: Give a clear, direct answer."
        if question and question.strip()
        else ""
    )
    prompt = (
        "Analyze this uploaded image carefully and return a clear, well-structured visual report with:\n"
        "1. **Visual Summary**: What the image/chart depicts (type, subject, title, or setting).\n"
        "2. **Key Details & Readings**: Important objects, visible labels, text, or numeric values.\n"
        "3. **Visual Trap / Quality Audit**: If it is a chart or graph, check whether the Y-axis is truncated "
        "(doesn't start at 0), inverted, dual-axis mismatched, or has overlapping labels. If it is a regular photo, "
        "note framing, lighting, and clarity.\n"
        "4. **Takeaway**: One-sentence summary of the main insight."
        f"{q_part}"
    )

    body = {
        "model": model,
        "stream": False,
        "think": False,
        "options": {"temperature": 0.1, "num_predict": 420},
        "messages": [{"role": "user", "content": prompt, "images": [b64]}],
    }
    req = urllib.request.Request(
        f"{host}/api/chat",
        json.dumps(body).encode(),
        {"Content-Type": "application/json"},
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    t0 = time.time()
    res = json.loads(opener.open(req, timeout=180).read().decode())
    elapsed = round(time.time() - t0, 2)
    text = (res.get("message", {}) or {}).get("content", "").strip()
    return text, elapsed


def analyze_image(image_path: str, question: str = "", model: str = "qwen3.5:0.8b") -> dict:
    """Run deterministic telemetry + optional local Ollama VLM inspection and export a Markdown report."""
    if not image_path or not os.path.exists(image_path):
        raise ValueError("No valid image file provided.")

    telemetry = compute_image_telemetry(image_path)
    ai_text = ""
    elapsed = 0.0
    ai_status = "ok"
    ai_error = None
    try:
        ai_text, elapsed = _ollama_analyze(image_path, question, model)
        if not ai_text:
            ai_status = "empty"
    except Exception as exc:
        ai_status = "offline"
        ai_error = str(exc)

    kind_hint = (
        "Chart / Diagram / Graphic (flat-color coverage >= 55%)"
        if telemetry["likely_chart_or_graphic"]
        else "Natural Photo / Complex Scene"
    )
    swatches = " ".join(f"`{c}`" for c in telemetry["dominant_colors"])

    lines = [
        "## Visual Analysis Report",
        "",
        f"**File:** `{os.path.basename(image_path)}` | **Dimensions:** `{telemetry['width']} x {telemetry['height']} px` "
        f"(`{telemetry['format']}`, `{telemetry['file_kb']} KB`) | **Detected Type:** {kind_hint}",
        "",
        "### Image Telemetry",
        f"- **Mean Brightness:** `{telemetry['mean_brightness']} / 255` | **RMS Contrast:** `{telemetry['rms_contrast']}`",
        f"- **Top-5 Color Coverage:** `{telemetry['top5_color_coverage_pct']}%`",
        f"- **Dominant Shades:** {swatches}",
        "",
    ]

    if ai_status == "ok":
        lines += [
            f"### AI Visual Description & Audit (`{model}` in `{elapsed}s`)",
            "",
            ai_text,
        ]
    else:
        lines += [
            "### AI Visual Description",
            f"_Local Ollama vision model (`{model}`) was unavailable (`{ai_status}`"
            + (f": {ai_error}" if ai_error else "")
            + "). Showing deterministic pixel telemetry above._",
        ]

    report_md = "\n".join(lines) + "\n"
    report_path = os.path.join(tempfile.gettempdir(), f"vtf_report_{int(time.time() * 1000)}.md")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report_md)

    return {
        "report_md": report_md,
        "report_path": report_path,
        "telemetry": telemetry,
        "ai_status": ai_status,
        "latency_s": elapsed,
    }
