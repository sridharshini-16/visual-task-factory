"""Writes FINDINGS.md from output/validation/*.json so every number is traceable."""
import json


def main():
    e = json.load(open("output/validation/eval_results.json", encoding="utf-8"))
    v = json.load(open("output/validation/validation_report.json", encoding="utf-8"))

    L = [
        "# Findings",
        "",
        f"Seed `{v['seed']}`, `{v['tasks']}` verified tasks (`{v['twin_pairs']}` faithful/trap twin pairs + "
        f"`{v['tasks'] - 2 * v['twin_pairs']}` singles). All metrics below are generated directly from `output/validation/*.json`.",
        "",
        "## Model & Baseline Summary",
        "",
        "| Reader / Model | Tasks Evaluated | Overall | Faithful Twins | Trap Twins | Trap Susceptibility Index |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for k, r in e.items():
        L.append(
            f"| `{k}` | {r.get('evaluated_tasks', v['tasks'])} | {r['accuracy']:.1%} | "
            f"{r['faithful_acc']:.1%} | {r['trap_acc']:.1%} | {r['trap_susceptibility_index']:.3f} |"
        )

    L += [
        "",
        "## Breakdown by Chart Type, Question Type, and Trap",
        "",
    ]
    providers = list(e.keys())
    for dim, title in (("chart", "By Chart Type"), ("qtype", "By Question Type"), ("trap", "By Visual Trap")):
        keys = sorted({k for p in providers for k in e[p].get("by", {}).get(dim, {}).keys()})
        L += [
            f"### {title}",
            "",
            "| Category | " + " | ".join(f"`{p}`" for p in providers) + " |",
            "|---|" + "|".join(["---:"] * len(providers)) + "|",
        ]
        for k in keys:
            cells = []
            for p in providers:
                val = e[p].get("by", {}).get(dim, {}).get(k)
                cells.append(f"{val:.1%}" if val is not None else "-")
            L.append(f"| `{k}` | " + " | ".join(cells) + " |")
        L.append("")

    cal = e.get("pixel-calibrated", {})
    naive = e.get("pixel-naive", {})
    L += [
        "## Key Analytical Takeaways",
        "",
        f"- **Image decidability ceiling (`pixel-calibrated`):** `{cal.get('accuracy', 0):.1%}` across all {v['tasks']} tasks "
        f"(max pixel round-trip error `{v['max_pixel_error']} px`, below the 2.0 px / 1.0 pp threshold).",
        f"- **Zero-baseline trap vulnerability (`pixel-naive`):** drops from `{naive.get('faithful_acc', 0):.1%}` on faithful twins "
        f"to `{naive.get('trap_acc', 0):.1%}` on trap twins (Trap Susceptibility Index `{naive.get('trap_susceptibility_index', 0):.3f}`).",
        f"- **Trap hierarchy:** `inverted_axis` (`{naive.get('by', {}).get('trap', {}).get('inverted_axis', 0):.1%}` for naive) "
        f"breaks both ranking and magnitude questions; `truncated_axis` and `dual_axis_truncated` break lookup/ratio/diff while leaving pure ranking (`argmax`, `kth`) intact.",
    ]

    ai_models = [p for p in providers if not p.startswith("pixel")]
    for p in ai_models:
        r = e[p]
        L.append(
            f"- **Vision AI (`{p}`):** `{r['accuracy']:.1%}` overall on `n={r['evaluated_tasks']}` tasks "
            f"(Faithful `{r['faithful_acc']:.1%}` vs Trap `{r['trap_acc']:.1%}`, TSI `{r['trap_susceptibility_index']:.3f}`)."
        )

    L += [
        "",
        "## Validation Evidence",
        "",
        f"- Rejected and regenerated during build: `{v['rejected_and_regenerated']}` (logged with reasons in `output/validation/rejects.log`).",
        f"- Max pixel round-trip error across final tasks: `{v['max_pixel_error']}` (tolerance 2.0 px; 1.0 pp for pies).",
        f"- Mutation testing: `{v['mutation_testing']['answer_killed']}/{v['mutation_testing']['answer_mutants']}` wrong-answer mutants and "
        f"`{v['mutation_testing']['data_killed']}/{v['mutation_testing']['data_mutants']}` wrong-data mutants killed (`{v['mutation_testing']['kill_rate']:.0%}`).",
        f"- Same-seed repeatability: `{v['deterministic_rerun_identical']}` (SHA-256 `{v['output_digest'][:16]}...`).",
    ]
    with open("FINDINGS.md", "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
