"""Score the test predictions of every run with the full metric suite of AtomBench.

    python score_with_atombench.py                      # experiment_1 and experiment_3
    python score_with_atombench.py experiment_3         # only these
    python score_with_atombench.py --jobs 32 experiment_1

experiment_1 is EXP1 of the manuscript and experiment_3 is EXP2 of the manuscript.

For every run that has a predictions csv, this calls atombench.metrics.compute_metrics
and saves the result as atombench_metrics.json next to the csv:

    atombench_commit   git commit of the atombench submodule that did the scoring
    settings           the arguments given to AtomBench
    metrics            the metrics dictionary of atombench.metrics.summarize
    records            one record per row of the predictions csv (every per-structure value)

A run is scored once: it is skipped if atombench_metrics.json is newer than the
predictions csv. Delete that file to score the run again (for example after AtomBench
changes). Afterwards, port_scores.py copies these files into the database.

If the script stops for any reason, start it again: the result of every finished run
is already saved, so it continues with the first run that is not scored. A run that
fails does not stop the others; it is listed at the end and retried by the next start.

Needs atombench, pymatgen and average-minimum-distance:
    sbatch score_with_atombench.sbatch          # on atomgptlab03, then ports to the database
or on the login node /data/ccamp104/envs/csp-score-x86/bin/python.
"""
import json
import math
import subprocess
import sys
from pathlib import Path

import database
from port_scores import EXPERIMENTS

AMD_K = 100        # length of the AMD vectors
SYMPREC = 0.1      # symmetry tolerance (Angstrom)
KMIN = 10          # fewest structures for a crystal system to be reported
MIN_VOLUME = 1.0   # cubic Angstrom; a smaller predicted cell is not scored
TIME_LIMIT = 120   # seconds allowed for one structure


def without_nan(value):
    """The same value with every NaN or infinity replaced by None, so that it is valid JSON."""
    if isinstance(value, dict):
        return {key: without_nan(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [without_nan(item) for item in value]
    if hasattr(value, "item"):          # a numpy number
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def score_run(run_directory, jobs, atombench_commit):
    """Score one run. Returns "scored", "already scored" or "no predictions"."""
    import pandas as pd
    from atombench.metrics import compute_metrics

    run_directory = Path(run_directory)
    config_file = run_directory / "config.json"
    if not config_file.exists():
        return "no predictions"
    config = json.loads(config_file.read_text())
    predictions = run_directory / config["csv_out"]
    # An empty csv means the run has not written its test predictions yet.
    if not predictions.exists() or predictions.stat().st_size == 0:
        return "no predictions"

    saved = run_directory / "atombench_metrics.json"
    if saved.exists() and saved.stat().st_mtime >= predictions.stat().st_mtime:
        return "already scored"

    table = pd.read_csv(predictions)
    metrics, records = compute_metrics(
        table, run_directory.name, amd_k=AMD_K, symprec=SYMPREC, kmin=KMIN, min_volume=MIN_VOLUME,
        time_limit=TIME_LIMIT, jobs=jobs, n_test=config["num_test"], return_records=True)
    # Write to a temporary file first and rename it, so that a crash in the middle of
    # writing never leaves half a file that looks like a scored run.
    temporary = run_directory / "atombench_metrics.json.partial"
    temporary.write_text(json.dumps(without_nan({
        "atombench_commit": atombench_commit,
        "settings": {"amd_k": AMD_K, "symprec": SYMPREC, "kmin": KMIN, "min_volume": MIN_VOLUME,
                     "time_limit": TIME_LIMIT, "n_test": config["num_test"]},
        "metrics": metrics,
        "records": records,
    })) + "\n")
    temporary.replace(saved)
    return "scored"


def main():
    arguments = sys.argv[1:]
    jobs = 16
    if "--jobs" in arguments:
        position = arguments.index("--jobs")
        jobs = int(arguments[position + 1])
        del arguments[position:position + 2]
    which = arguments or ["experiment_1", "experiment_3"]

    atombench_commit = subprocess.run(
        ["git", "-C", str(database.REPO / "atombench"), "rev-parse", "HEAD"],
        capture_output=True, text=True, check=True).stdout.strip()
    # The commit is saved with every result, so the files of the submodule must be
    # exactly those of the commit.
    changed = subprocess.run(
        ["git", "-C", str(database.REPO / "atombench"), "status", "--porcelain", "--untracked-files=no"],
        capture_output=True, text=True, check=True).stdout.strip()
    if changed:
        sys.exit(f"the atombench submodule has uncommitted changes; commit them first:\n{changed}")
    # The commit above is that of the submodule, so the scoring must use the submodule.
    import atombench
    if Path(atombench.__file__).resolve().parent != database.REPO / "atombench" / "atombench":
        sys.exit(f"wrong AtomBench: {atombench.__file__} is not the atombench submodule of this repository")
    print(f"atombench commit {atombench_commit}, {jobs} processes", flush=True)

    failed = []
    for experiment in which:
        counts = {"scored": 0, "already scored": 0, "no predictions": 0, "failed": 0}
        for run_directory, _ in EXPERIMENTS[experiment]():
            # A run that fails is reported and the next run is scored; it does not stop the job.
            try:
                outcome = score_run(run_directory, jobs, atombench_commit)
            except Exception as error:
                outcome = "failed"
                failed.append(str(run_directory))
                print(f"FAILED {run_directory}: {type(error).__name__}: {error}", flush=True)
            counts[outcome] += 1
            if outcome == "scored":
                print("scored", run_directory, flush=True)
        print(f"{experiment}: {counts}", flush=True)
    if failed:
        sys.exit(f"{len(failed)} runs failed; run this script again to retry them")


if __name__ == "__main__":
    main()
