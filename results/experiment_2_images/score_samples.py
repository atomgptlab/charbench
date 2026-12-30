#!/usr/bin/env python3
"""Compute the AMD error of every sampled crystal of the four sampling runs in this directory.

    /data/ccamp104/envs/csp-score-x86/bin/python score_samples.py     (on the login node)

Reads <modality>/<run>/samples/materials.jsonl and samples.jsonl of every run
written by make_job_files.py, and writes two files next to this script:

    errors.csv   one row per sampled text that parsed as a crystal: modality,
                 run (without_image or with_image), material id, number of the
                 sampled text for that material, its AMD error against the
                 true crystal (empty where it could not be computed), and
                 whether its reduced formula is the true one
    report.json  one entry per run and material: how many texts were sampled,
                 parsed and scored, the mean and the median AMD error, the AMD
                 error of the structure made by always picking the most likely
                 token, and whether that structure repeats the test prediction
                 of the training run (which shows the right weights were loaded)

The AMD error is the one used everywhere else in this project
(results/compiled_runs/score_runs.py): the largest absolute difference
between the two AMD vectors, k = 100.
"""
import csv
import json
import statistics
import sys
from multiprocessing import Pool

from make_job_files import HERE, MATERIALS, RUNS, TRAINED

sys.path.insert(0, str(HERE.parent / "compiled_runs"))
from score_runs import score_pair  # noqa: E402


def read_lines(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def test_predictions(training_dir):
    """Material id -> the test prediction of the training run (a POSCAR text)."""
    config = json.loads((training_dir / "config.json").read_text())
    with (training_dir / config["csv_out"]).open(newline="") as f:
        return {row["id"]: row["prediction"].replace("\\n", "\n") for row in csv.DictReader(f)}


def main():
    error_rows = []
    report = []
    with Pool(12) as pool:
        for modality in MATERIALS:
            for run, training in RUNS.items():
                samples_dir = HERE / modality / run / "samples"
                materials = read_lines(samples_dir / "materials.jsonl")
                samples = read_lines(samples_dir / "samples.jsonl")
                target = {m["id"]: m["target_poscar"] for m in materials}
                parsed = [s for s in samples if s["parsed"]]

                # AMD error of every parsed sample against the true crystal.
                jobs = [("poscar_csv", n, target[s["id"]], s["poscar"]) for n, s in enumerate(parsed)]
                errors = {m["id"]: [] for m in materials}
                for n, amd_error, _, formula_ok in pool.map(score_pair, jobs):
                    s = parsed[n]
                    if amd_error is not None:
                        errors[s["id"]].append(amd_error)
                    error_rows.append([modality, run, s["id"], s["output_number"],
                                       "" if amd_error is None else amd_error, formula_ok])

                # The structure made by always picking the most likely token.
                before = test_predictions(TRAINED / training.format(modality=modality))
                for m in materials:
                    most_likely_error = None
                    if m["most_likely_parsed"]:
                        job = ("poscar_csv", m["id"], m["target_poscar"], m["most_likely_poscar"])
                        most_likely_error = score_pair(job)[1]
                    i = m["id"]
                    report.append({
                        "modality": modality,
                        "run": run,
                        "id": i,
                        "sampled_texts": sum(s["id"] == i for s in samples),
                        "different_sampled_texts": len({s["text"] for s in samples if s["id"] == i}),
                        "parsed": sum(s["id"] == i for s in parsed),
                        "parsed_with_amd_error": len(errors[i]),
                        "mean_amd_error": round(statistics.mean(errors[i]), 4),
                        "median_amd_error": round(statistics.median(errors[i]), 4),
                        "most_likely_amd_error": most_likely_error,
                        "most_likely_same_as_test_prediction": m["most_likely_poscar"] == before.get(i),
                    })

    with (HERE / "errors.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["modality", "run", "id", "output_number", "amd_error", "formula_ok"])
        writer.writerows(error_rows)
    (HERE / "report.json").write_text(json.dumps(report, indent=4) + "\n")

    for r in report:
        print(json.dumps(r))
    print(f"wrote errors.csv ({len(error_rows)} rows) and report.json in {HERE}")


if __name__ == "__main__":
    main()
