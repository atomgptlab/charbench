#!/usr/bin/env python3
"""Submit the train.sbatch jobs written by make_train_files.py.

Submits <model_class>/<model_name>/<dataset_name>/train.sbatch for every such
directory next to this script, or only for the model classes named. A directory
is skipped when its job is already pending or running (matched by Slurm job
name), or when it has finished: the predictions csv and its .misses.csv
together hold one row per test record. So it is safe to re-run after some jobs
fail or time out; only those are submitted again.

    python submit_train_jobs.py --dry-run            # only report
    python submit_train_jobs.py                      # every model class here
    python submit_train_jobs.py qwen3                # one model class
    python submit_train_jobs.py qwen3 --model Qwen3-4B-unsloth-bnb-4bit \\
        --dataset irgpt_dft_nosg                     # one job
    python submit_train_jobs.py qwen3 --force        # also redo finished ones
"""
import argparse
import csv
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
JOB_NAME = re.compile(r"^#SBATCH\s+--job-name=(\S+)", re.M)

csv.field_size_limit(sys.maxsize)


def queued_job_names() -> set[str]:
    """Names of this user's pending and running jobs."""
    out = subprocess.run(["squeue", "--me", "-h", "-o", "%j"],
                         check=True, capture_output=True, text=True).stdout
    return set(out.split())


def data_rows(path: Path) -> int:
    """Number of csv records after the header; 0 if there is no file."""
    if not path.exists():
        return 0
    with path.open(newline="") as f:
        return max(sum(1 for _ in csv.reader(f)) - 1, 0)


def progress(leaf: Path) -> tuple[int, int]:
    """Return (test records written, test records expected) for a directory.

    AtomGPT writes each test record to the predictions csv or to its
    .misses.csv as it generates, so a partly filled pair is an unfinished run.
    """
    config = json.loads((leaf / "config.json").read_text())
    predictions = leaf / Path(config["csv_out"]).name
    misses = predictions.with_suffix(".misses.csv")
    return data_rows(predictions) + data_rows(misses), config["num_test"]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("model_class", nargs="*",
                    help="model class directories (default: all of them here)")
    ap.add_argument("--model", action="append", metavar="NAME",
                    help="only this model directory name (repeatable)")
    ap.add_argument("--dataset", action="append", metavar="NAME",
                    help="only this dataset directory name (repeatable)")
    ap.add_argument("--force", action="store_true",
                    help="also submit directories that have finished")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    for name in args.model_class:
        if not (HERE / name).is_dir():
            sys.exit(f"No {name}/ directory here")
    classes = args.model_class or sorted(p.name for p in HERE.iterdir() if p.is_dir())
    scripts = []
    for name in classes:
        for script in sorted((HERE / name).glob("*/*/train.sbatch")):
            leaf = script.parent
            if args.model and leaf.parent.name not in args.model:
                continue
            if args.dataset and leaf.name not in args.dataset:
                continue
            scripts.append(script)
    if not scripts:
        sys.exit("Nothing to do: no matching train.sbatch (write them with make_train_files.py)")

    queued = queued_job_names()
    counts = {"submitted": 0, "queued": 0, "finished": 0}
    for script in scripts:
        leaf = script.parent
        label = str(leaf.relative_to(HERE))
        match = JOB_NAME.search(script.read_text())
        if not match:
            sys.exit(f"{script}: no '#SBATCH --job-name=' line")
        job_name = match.group(1)
        if job_name in queued:
            counts["queued"] += 1
            print(f"  queued     {label}  ({job_name} is pending or running)")
            continue
        written, expected = progress(leaf)
        if written >= expected and not args.force:
            counts["finished"] += 1
            print(f"  finished   {label}  ({written}/{expected} test records)")
            continue
        note = f"  (redo: {written}/{expected} test records)" if written else ""
        if args.dry_run:
            print(f"  would submit  {label}{note}")
        else:
            result = subprocess.run(["sbatch", "--parsable", str(script)],
                                    capture_output=True, text=True)
            if result.returncode:
                sys.exit(f"sbatch failed for {script} after {counts['submitted']} "
                         f"submissions:\n{result.stderr.strip()}")
            print(f"  submitted  {label}  job {result.stdout.strip()}{note}")
        counts["submitted"] += 1
        queued.add(job_name)

    verb = "Would submit" if args.dry_run else "Submitted"
    print(f"{verb} {counts['submitted']} of {len(scripts)} jobs; {counts['queued']} already "
          f"pending or running; {counts['finished']} finished (use --force to redo)")


if __name__ == "__main__":
    main()
