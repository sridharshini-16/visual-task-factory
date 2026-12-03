"""Writes FINDINGS.md from output/validation/*.json so every number is traceable."""
import json
e = json.load(open("output/validation/eval_results.json")); v = json.load(open("output/validation/validation_report.json"))
L = ["# Findings", "", f"Seed {v['seed']}, {v['tasks']} tasks ({v['twin_pairs']} faithful/trap twin pairs + singles). All numbers come from `output/validation/*.json`.", "",
     "**Scope note:** no commercial vision model was run in the build environment (no API key available). The rows below are two deterministic non-AI readers. "
     "Real model results can be added with `python run.py --models anthropic:<model-id>` (harness included, untested here).", "",
     "| Reader | Overall | Faithful twins | Trap twins | Trap Susceptibility Index |", "|---|---|---|---|---|"]
for k, r in e.items():
    L.append(f"| {k} | {r['accuracy']:.1%} | {r['faithful_acc']:.1%} | {r['trap_acc']:.1%} | {r['trap_susceptibility_index']:.2f} |")
n = e["pixel-naive"]
L += ["", "## What the data says", "",
      f"- `pixel-calibrated` (reads axes correctly) is the ceiling: {e['pixel-calibrated']['accuracy']:.1%}, so the images themselves decide the answers. Its single miss (S001) is an exact sum on a labeled bar chart where one bar is off by 1 px; a reader of the printed labels would be exact, so the 0-tolerance task was kept.",
      f"- `pixel-naive` assumes bars/lines start at zero. It stays at {n['faithful_acc']:.1%} on faithful twins but falls to {n['trap_acc']:.1%} on trap twins: the trap, not the question, causes the failure (Trap Susceptibility Index {n['trap_susceptibility_index']:.2f}).",
      f"- By question type for the naive reader: " + ", ".join(f"{k} {x:.0%}" for k, x in n["by"]["qtype"].items()) + ". Ranking questions (argmax, kth) survive a truncated axis; magnitude questions (lookup, diff, ratio) break.",
      f"- By trap: " + ", ".join(f"{k} {x:.0%}" for k, x in n["by"]["trap"].items()) + ". The dual-axis trap is the most damaging.",
      "", "## Validation evidence", "",
      f"- Rejected and regenerated during generation: {v['rejected_and_regenerated']} (reasons in `output/validation/rejects.log`, mostly pixel round-trip failures such as markers hidden behind bars).",
      f"- Max pixel round-trip error across final tasks: {v['max_pixel_error']} (tolerance 2 px; 1 pp for pies).",
      f"- Mutation testing: {v['mutation_testing']['answer_killed']}/{v['mutation_testing']['answer_mutants']} wrong-answer mutants and {v['mutation_testing']['data_killed']}/{v['mutation_testing']['data_mutants']} wrong-data mutants rejected.",
      f"- Re-run with the same seed is byte-identical: {v['deterministic_rerun_identical']} (digest `{v['output_digest'][:16]}...`)."]
open("FINDINGS.md", "w").write("\n".join(L) + "\n")
