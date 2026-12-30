#!/usr/bin/env python3
"""Submit the Experiment 3 training jobs written by make_train_files.py.

A run is skipped when its job is already pending or running (matched by Slurm job
name) or when it has finished: the predictions csv and its .misses.csv together hold
one row per test record. So it is safe to run again after some jobs fail or time out.

    python submit_train_jobs.py --dry-run     # only report
    python submit_train_jobs.py               # submit all
    python submit_train_jobs.py --pair qwen --arm vlm_image
    python submit_train_jobs.py --force       # also redo finished runs
"""
import argparse
import csv
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from runs import all_runs  # noqa: E402

JOB_NAME = re.compile(r"^#SBATCH\s+--job-name=(\S+)", re.M)
csv.field_size_limit(sys.maxsize)


def queued_job_names():
    out = subprocess.run(["squeue", "--me", "-h", "-o", "%j"], check=True, capture_output=True, text=True).stdout
    return set(out.split())


def data_rows(path):
    if not path.exists():
        return 0
    with path.open(newline="") as f:
        return max(sum(1 for _ in csv.reader(f)) - 1, 0)


def progress(leaf):
    """(test records written, test records expected)"""
    config = json.loads((leaf / "config.json").read_text())
    predictions = leaf / config["csv_out"]
    return data_rows(predictions) + data_rows(predictions.with_suffix(".misses.csv")), config["num_test"]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for option in ("pair", "arm", "modality", "configuration"):
        parser.add_argument(f"--{option}", action="append", metavar="NAME", help=f"only this {option} (repeatable)")
    parser.add_argument("--force", action="store_true", help="also submit runs that have finished")
    parser.add_argument("--dry-run", action="store_true")
    arguments = parser.parse_args()

    runs = [
        run for run in all_runs()
        if all(getattr(arguments, option) is None or run[option] in getattr(arguments, option)
               for option in ("pair", "arm", "modality", "configuration"))
    ]
    queued = queued_job_names()
    counts = {"submitted": 0, "queued": 0, "finished": 0, "no script": 0}

    for run in runs:
        leaf = run["leaf"]
        label = str(leaf.relative_to(HERE))
        script = leaf / "train.sbatch"
        if not script.exists():
            counts["no script"] += 1
            print(f"  no script  {label}  (write it with make_train_files.py)")
            continue
        job_name = JOB_NAME.search(script.read_text()).group(1)
        if job_name in queued:
            counts["queued"] += 1
            print(f"  queued     {label}")
            continue
        written, expected = progress(leaf)
        if written >= expected and not arguments.force:
            counts["finished"] += 1
            print(f"  finished   {label}  ({written}/{expected} test records)")
            continue

        if arguments.dry_run:
            print(f"  would submit  {label}")
        else:
            result = subprocess.run(["sbatch", "--parsable", str(script)], capture_output=True, text=True)
            if result.returncode:
                sys.exit(f"sbatch failed for {script} after {counts['submitted']} submissions:\n{result.stderr.strip()}")
            print(f"  submitted  {label}  job {result.stdout.strip()}")
        counts["submitted"] += 1
        queued.add(job_name)

    verb = "Would submit" if arguments.dry_run else "Submitted"
    print(f"\n{verb} {counts['submitted']} of {len(runs)} runs; {counts['queued']} pending or running; "
          f"{counts['finished']} finished; {counts['no script']} without train.sbatch")


if __name__ == "__main__":
    main()
