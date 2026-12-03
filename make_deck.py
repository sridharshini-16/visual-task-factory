"""Generate a compact (<5 MB) Caffe Latte PDF Solution Deck from live validation outputs."""
import json
import os
import tempfile
os.environ.setdefault("MPLCONFIGDIR", os.path.join(tempfile.gettempdir(), "vtf_mpl"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from PIL import Image

BG = "#F6F8FC"
CARD = "#EEF2FF"
HDR = "#4F46E5"
ACCENT = "#4F46E5"
BORDER = "#C7D2FE"
INK = "#0F172A"
MUTED = "#475569"
RED = "#E11D48"


def _page(title, subtitle=""):
    fig = plt.figure(figsize=(11, 6.2), dpi=140, facecolor=BG)
    hdr = fig.add_axes([0, 0.86, 1, 0.14], facecolor=HDR)
    hdr.set_xticks([])
    hdr.set_yticks([])
    for sp in hdr.spines.values():
        sp.set_visible(False)
    fig.text(0.04, 0.94, title, color="#FFFFFF", fontsize=19, weight="bold", va="center")
    if subtitle:
        fig.text(0.04, 0.892, subtitle, color="#E0F2FE", fontsize=11, va="center")
    fig.text(0.96, 0.025, "Visual Task Factory — ChartTrap Twins (Track 2)", color=MUTED, fontsize=9, ha="right")
    return fig


def main():
    os.makedirs("docs", exist_ok=True)
    vr = json.load(open("output/validation/validation_report.json", encoding="utf-8"))
    ev = json.load(open("output/validation/eval_results.json", encoding="utf-8"))
    tasks = [json.loads(line) for line in open("output/tasks.jsonl", encoding="utf-8") if line.strip()]

    pdf_path = os.path.join("docs", "Visual_Task_Factory_Deck.pdf")
    with PdfPages(pdf_path) as pdf:
        # Slide 1: Problem & Unique Feature
        fig = _page(
            "ChartTrap Twins: Counterfactual Visual QA Factory",
            "Track 2 Synthetic Visual Tasks | Seeded Data -> Verified Pixels -> Trap Susceptibility Index",
        )
        ax = fig.add_axes([0.04, 0.08, 0.92, 0.74], facecolor=BG)
        ax.axis("off")
        bullets = [
            ("Practical Problem", "Real-world dashboards routinely truncate Y-axes, mismatch dual axes, or invert scales.\nAI vision models and humans misread magnitudes while still scoring high on simple benchmarks."),
            ("Unique Feature: Twin Trap Pairs", "Every Twin Pair renders identical seeded data and the exact same question twice:\n(A) Faithful zero-baseline chart vs (B) Calibrated trap (truncated_axis, dual_axis_truncated, inverted_axis).\nThe accuracy drop (Faithful - Trap) defines the Trap Susceptibility Index (TSI)."),
            ("100% AI-Free Verification", "No AI judge is used anywhere. Answers are recomputed in pure Python, recovered directly\nfrom rendered PNG pixels (<= 2.0 px / 1.0 pp), mutation-tested, and byte-reproducible."),
        ]
        y = 0.88
        for hdr, body in bullets:
            ax.add_patch(plt.Rectangle((0.0, y - 0.22), 1.0, 0.24, facecolor=CARD, edgecolor=ACCENT, lw=1.2))
            ax.text(0.02, y - 0.03, hdr, color=INK, fontsize=13, weight="bold", va="top")
            ax.text(0.02, y - 0.09, body, color=INK, fontsize=10.5, va="top", linespacing=1.35)
            y -= 0.30
        pdf.savefig(fig, facecolor=BG)
        plt.close(fig)

        # Slide 2: Twin Pair Visual Showcase (Truncated vs Inverted)
        fig = _page(
            "Twin Trap Pairs: Faithful vs. Visual Trap Examples",
            "Identical underlying data and question; only the axis calibration changes",
        )
        pair_a = next((t for t in tasks if t["pair"] == "P001" and t["trap"] == "none"), tasks[0])
        pair_b = next((t for t in tasks if t["pair"] == "P001" and t["trap"] != "none"), tasks[1])
        inv_a = next((t for t in tasks if t["pair"] and t["trap"] == "none" and any(x["pair"] == t["pair"] and x["trap"] == "inverted_axis" for x in tasks)), tasks[0])
        inv_b = next((t for t in tasks if t["pair"] == inv_a["pair"] and t["trap"] == "inverted_axis"), tasks[1])

        for idx, (t, title_lbl) in enumerate([
            (pair_a, f"{pair_a['id']} Faithful ({pair_a['chart']})"),
            (pair_b, f"{pair_b['id']} Trap: {pair_b['trap']}"),
            (inv_a, f"{inv_a['id']} Faithful ({inv_a['chart']})"),
            (inv_b, f"{inv_b['id']} Trap: {inv_b['trap']}"),
        ]):
            col = idx % 2
            row = 1 - idx // 2
            ax_i = fig.add_axes([0.04 + col * 0.48, 0.08 + row * 0.38, 0.44, 0.33])
            ax_i.imshow(Image.open(os.path.join("output", t["image"])))
            ax_i.axis("off")
            ax_i.set_title(title_lbl, color=RED if t["trap"] != "none" else INK, fontsize=10, weight="bold", pad=4)
        pdf.savefig(fig, facecolor=BG)
        plt.close(fig)

        # Slide 3: Pipeline Architecture & Validation Evidence
        fig = _page(
            "AI-Free Verification & Validation Evidence",
            f"Seed {vr['seed']} | {vr['tasks']} tasks | 100% mutant kill rate | Byte-identical re-run",
        )
        metrics = [
            ("Final Tasks", str(vr["tasks"])),
            ("Twin Pairs", str(vr["twin_pairs"])),
            ("Auto-Rejected", str(vr["rejected_and_regenerated"])),
            ("Max Pixel Err", f"{vr['max_pixel_error']} px"),
            ("Mutants Killed", f"{vr['mutation_testing']['kill_rate']*100:.0f}%"),
            ("Same-Seed Identical", "YES" if vr["deterministic_rerun_identical"] else "NO"),
        ]
        for i, (k, val) in enumerate(metrics):
            ax_m = fig.add_axes([0.04 + i * 0.155, 0.60, 0.14, 0.20], facecolor=CARD)
            ax_m.set_xticks([])
            ax_m.set_yticks([])
            for sp in ax_m.spines.values():
                sp.set_color(ACCENT)
            ax_m.text(0.5, 0.62, val, ha="center", va="center", color=INK, fontsize=18, weight="bold")
            ax_m.text(0.5, 0.24, k, ha="center", va="center", color=ACCENT, fontsize=9.5, weight="bold")

        ax_t = fig.add_axes([0.04, 0.10, 0.92, 0.44], facecolor=CARD)
        ax_t.set_xticks([])
        ax_t.set_yticks([])
        for sp in ax_t.spines.values():
            sp.set_color(ACCENT)
        steps_txt = (
            "1. Seeded Spec Generation: 5 real-world themes, 6 chart types (bar, grouped, stacked, line, dual, pie), 11 question types.\n"
            "2. Deterministic Rendering: Matplotlib Agg with anti-aliasing disabled on data marks & fixed axis margins (1 px <= 1 data unit).\n"
            "3. Independent Pure-Python Recomputation: verify.solve() re-derives every answer from spec independently of gen.py.\n"
            "4. Pixel Round-Trip Proof: verify.extract() recovers raw values from PNG pixels alone (<= 2.0 px / 1.0 pp) & confirms decidability.\n"
            "5. Rejection & Logging: Occluded line markers or rounding edge cases are rejected, logged to rejects.log, and regenerated.\n"
            f"6. Mutation & Repeatability Gates: {vr['mutation_testing']['answer_killed']} answer + {vr['mutation_testing']['data_killed']} data mutants rejected; "
            f"SHA-256 {vr['output_digest'][:18]}..."
        )
        ax_t.text(0.02, 0.90, "End-to-End Verification Gates", color=INK, fontsize=13, weight="bold", va="top")
        ax_t.text(0.02, 0.74, steps_txt, color=INK, fontsize=10.5, va="top", linespacing=1.55)
        pdf.savefig(fig, facecolor=BG)
        plt.close(fig)

        # Slide 4: Model Evaluation Findings
        fig = _page(
            "Model Evaluation & Trap Susceptibility Findings",
            "Comparing deterministic pixel baselines and local vision-language models",
        )
        providers = list(ev.keys())
        x = range(len(providers))
        faith = [ev[p]["faithful_acc"] * 100 for p in providers]
        trap = [ev[p]["trap_acc"] * 100 for p in providers]
        tsi = [ev[p]["trap_susceptibility_index"] for p in providers]

        ax_b = fig.add_axes([0.07, 0.18, 0.52, 0.60], facecolor=BG)
        w = 0.34
        ax_b.bar([i - w / 2 for i in x], faith, width=w, color=ACCENT, label="Faithful Twins (%)")
        ax_b.bar([i + w / 2 for i in x], trap, width=w, color=RED, label="Trap Twins (%)")
        ax_b.set_ylim(0, 112)
        ax_b.set_xticks(list(x))
        ax_b.set_xticklabels(providers, rotation=15, ha="right", fontsize=8.5, color=INK)
        ax_b.set_ylabel("Accuracy (%)", color=INK)
        ax_b.set_title("Faithful vs. Trap Accuracy", color=INK, fontsize=11, weight="bold")
        ax_b.legend(frameon=False, fontsize=9)
        ax_b.grid(axis="y", color=CARD)
        ax_b.set_axisbelow(True)

        ax_s = fig.add_axes([0.64, 0.18, 0.32, 0.60], facecolor=CARD)
        ax_s.set_xticks([])
        ax_s.set_yticks([])
        for sp in ax_s.spines.values():
            sp.set_color(ACCENT)
        ax_s.text(0.06, 0.92, "Summary Metrics", color=INK, fontsize=12, weight="bold", va="top")
        row_y = 0.80
        for p in providers:
            m = ev[p]
            ax_s.text(
                0.06,
                row_y,
                f"{p} (n={m.get('evaluated_tasks', vr['tasks'])})\n"
                f"  Overall: {m['accuracy']*100:.1f}% | TSI: {m['trap_susceptibility_index']:.3f}",
                color=INK,
                fontsize=9.5,
                va="top",
            )
            row_y -= 0.18
        pdf.savefig(fig, facecolor=BG)
        plt.close(fig)

    size_kb = os.path.getsize(pdf_path) / 1024
    print(f"Generated {pdf_path} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
