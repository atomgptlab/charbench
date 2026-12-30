#!/usr/bin/env python3
"""Compute the AMD error of every sampled crystal of Experiment 2.

    python score_samples.py                 # the 56 runs
    python score_samples.py --reduced-set   # the quick check

Reads samples/materials.jsonl and samples/samples.jsonl of every run that has
them, and writes two files (next to this script, or in reduced_set/):

    errors.csv   one row per sampled text that parsed as a crystal: model,
                 information configuration, modality, material id, number of
                 the sampled text for that material, and its AMD error
                 against the true crystal (empty where it could not be computed)
    report.json  one entry per run: how many texts were sampled, parsed and
                 scored, how many generation batches crashed, which materials
                 ended with fewer than 30 errors, and whether the structure
                 made by always picking the most likely token repeats the
                 Experiment 1 test prediction

The AMD error is the one used everywhere else in this project
(results/compiled_runs/score_runs.py): the largest absolute difference
between the two AMD vectors, k = 100.

Needs pymatgen and average-minimum-distance: run it with score_samples.sbatch.
"""
import argparse
import csv
import json
import sys
from multiprocessing import Pool

from runs import HERE, NUM_PARSED, all_runs

sys.path.insert(0, str(HERE.parent / "compiled_runs"))
from score_runs import score_pair  # noqa: E402


def read_lines(path):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def experiment_1_predictions(run):
    """Material id -> the Experiment 1 test prediction (a POSCAR text)."""
    config = json.loads(run["training_config"].read_text())
    path = run["training_dir"] / config["csv_out"]
    if not path.exists():
        return {}
    with path.open(newline="") as f:
        return {row["id"]: row["prediction"].replace("\\n", "\n") for row in csv.DictReader(f)}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--reduced-set", action="store_true")
    args = ap.parse_args()
    out_dir = HERE / "reduced_set" if args.reduced_set else HERE

    error_rows = []
    report = []
    with Pool(12) as pool:
        for run in all_runs(reduced_set=args.reduced_set):
            samples_dir = run["dir"] / "samples"
            materials = read_lines(samples_dir / "materials.jsonl")
            samples = read_lines(samples_dir / "samples.jsonl")
            if not materials:
                continue
            target = {m["id"]: m["target_poscar"] for m in materials}
            parsed = [s for s in samples if s["parsed"]]

            # AMD error of every parsed sample against the true crystal.
            jobs = [("poscar_csv", n, target[s["id"]], s["poscar"]) for n, s in enumerate(parsed)]
            errors_per_material = {m["id"]: 0 for m in materials}
            for (n, amd_error, _, formula_ok) in pool.map(score_pair, jobs):
                s = parsed[n]
                if amd_error is not None:
                    errors_per_material[s["id"]] += 1
                error_rows.append([run["model_name"], run["configuration"], run["modality"],
                                   s["id"], s["output_number"],
                                   "" if amd_error is None else amd_error, formula_ok])

            # The structure made by always picking the most likely token.
            before = experiment_1_predictions(run)
            most_likely = [m for m in materials if m["most_likely_parsed"]]
            jobs = [("poscar_csv", m["id"], m["target_poscar"], m["most_likely_poscar"]) for m in most_likely]
            most_likely_errors = {i: amd_error for (i, amd_error, _, _) in pool.map(score_pair, jobs)}

            summary_path = samples_dir / "summary.json"
            summary = json.loads(summary_path.read_text()) if summary_path.exists() else {}
            crashes = read_lines(samples_dir / "crashes.jsonl")
            report.append({
                "model_name": run["model_name"],
                "configuration": run["configuration"],
                "modality": run["modality"],
                "finished": bool(summary),
                "materials": len(materials),
                "sampled_texts": len(samples),
                "different_sampled_texts": len({s["text"] for s in samples}),
                "parsed": len(parsed),
                "parsed_with_amd_error": sum(errors_per_material.values()),
                "crashed_batches": len(crashes),
                "materials_with_too_few_parsed": summary.get("materials_with_too_few_parsed"),
                f"materials_with_fewer_than_{NUM_PARSED}_errors":
                    [i for i, n in errors_per_material.items() if n < NUM_PARSED],
                "most_likely_parsed": len(most_likely),
                "most_likely_same_as_experiment_1": sum(
                    m["most_likely_poscar"] == before.get(m["id"]) for m in most_likely),
                "most_likely_amd_error": most_likely_errors,
            })

    with (out_dir / "errors.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["model_name", "configuration", "modality", "id",
                         "output_number", "amd_error", "formula_ok"])
        writer.writerows(error_rows)
    (out_dir / "report.json").write_text(json.dumps(report, indent=4) + "\n")

    for r in report:
        print(json.dumps(r))
    print(f"{len(report)} runs with samples; wrote errors.csv ({len(error_rows)} rows) "
          f"and report.json in {out_dir}")


if __name__ == "__main__":
    main()
