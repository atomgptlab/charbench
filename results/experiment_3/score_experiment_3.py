"""Score the test predictions of every Experiment 3 run and write results.json.

Every run is scored the way results/compiled_runs/score_runs.py scores runs (its
functions are used here): ccRMSD from AMD vectors (k = 100), StructureMatcher RMSD,
match rate and formula consistency.

results.json has one row per pair, arm, modality and configuration: 72 rows. The 12
vlm_image rows of formula and formula_spg are copies of the vlm_text rows (see runs.py)
and say so in "copied_from". A run without a predictions csv is listed under "missing".

Needs pymatgen and average-minimum-distance (the csp-score environment, ARM only):
    sbatch score_experiment_3.sbatch

To score the smoketest runs (make_smoketest.py) instead, into smoketest/results.json:
    sbatch score_experiment_3.sbatch --smoketest
"""
import json
import os
import sys
from datetime import date
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "compiled_runs"))
from runs import CONFIGURATIONS, IMAGE_CONFIGURATIONS, all_runs  # noqa: E402
from score_runs import read_pairs, score_pair, summarize  # noqa: E402


def main():
    # With --smoketest, the runs are read from and the results written to smoketest/.
    # Only the runs the smoketest has are looked at.
    smoketest = "--smoketest" in sys.argv[1:]
    root = HERE / "smoketest" if smoketest else HERE
    n_workers = int(os.environ.get("SLURM_CPUS_PER_TASK", 4))
    rows, missing = [], []
    with Pool(n_workers) as pool:
        for run in all_runs():
            label = str(run["leaf"].relative_to(HERE))
            leaf = root / label
            if smoketest and not leaf.exists():
                continue
            config_file = leaf / "config.json"
            config = json.loads(config_file.read_text()) if config_file.exists() else None
            predictions = leaf / config["csv_out"] if config else None
            if predictions is None or not predictions.exists():
                missing.append(label)
                print(f"missing  {label}", flush=True)
                continue
            source = {"predictions_file": str(predictions), "predictions_format": "poscar_csv", "n_test": config["num_test"]}
            jobs = [("poscar_csv", *pair) for pair in read_pairs(source)]
            row = {key: run[key] for key in ("pair", "arm", "modality", "configuration", "model", "representation")}
            row["run_dir"] = str(leaf)
            row.update(summarize(source, pool.map(score_pair, jobs, chunksize=20)))
            rows.append(row)
            print(label, row["ccrmsd"], flush=True)

    # The vlm_image runs without a signal are the vlm_text runs.
    for row in [row for row in rows if row["arm"] == "vlm_text"]:
        if row["configuration"] in CONFIGURATIONS and row["configuration"] not in IMAGE_CONFIGURATIONS:
            rows.append({**row, "arm": "vlm_image", "representation": "image", "copied_from": "vlm_text"})

    results = {
        "_meta": {
            "generated": str(date.today()),
            "made_by": "results/experiment_3/score_experiment_3.py",
            "metrics": "as in results/compiled_runs/compiled_runs.json (_meta.metrics)",
            "copied_from": "the vlm_image formula and formula_spg rows repeat the vlm_text rows: without a signal the two runs are the same",
        },
        "runs": rows,
        "missing": missing,
    }
    (root / "results.json").write_text(json.dumps(results, indent=1) + "\n")
    print(f"wrote {root / 'results.json'}: {len(rows)} rows, {len(missing)} runs missing")


if __name__ == "__main__":
    main()
