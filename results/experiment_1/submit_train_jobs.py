#!/usr/bin/env python3
"""Submit the Experiment 1 training jobs written by make_train_files.py.

Submits train.sbatch for every leaf directory. A directory is skipped when its
job is already pending or running (matched by Slurm job name) or when it has
finished: the predictions csv and its .misses.csv together hold one row per
test record. So it is safe to re-run after some jobs fail or time out.

    python submit_train_jobs.py --dry-run            # only report
    python submit_train_jobs.py                      # submit all
    python submit_train_jobs.py --model qwen3        # one model class
    python submit_train_jobs.py --model qwen3 --modality ir --configuration formula_signal
    python submit_train_jobs.py --force              # also redo finished ones
"""
import argparse
import csv
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_model_dirs import MODELS, CONFIGURATIONS, MODALITIES

HERE = Path(__file__).resolve().parent
JOB_NAME = re.compile(r"^#SBATCH\s+--job-name=(\S+)", re.M)
csv.field_size_limit(sys.maxsize)


def queued_job_names() -> set[str]:
    out = subprocess.run(["squeue", "--me", "-h", "-o", "%j"],
                         check=True, capture_output=True, text=True).stdout
    return set(out.split())


def data_rows(path: Path) -> int:
    if not path.exists():
        return 0
    with path.open(newline="") as f:
        return max(sum(1 for _ in csv.reader(f)) - 1, 0)


def progress(leaf: Path) -> tuple[int, int]:
    config = json.loads((leaf / "config.json").read_text())
    predictions = leaf / Path(config["csv_out"]).name
    misses = predictions.with_suffix(".misses.csv")
    return data_rows(predictions) + data_rows(misses), config["num_test"]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--model", action="append", metavar="CLASS",
                    help="only this model class (repeatable)")
    ap.add_argument("--configuration", action="append", metavar="NAME",
                    help="only this configuration (repeatable)")
    ap.add_argument("--modality", action="append", metavar="NAME",
                    help="only this modality (repeatable)")
    ap.add_argument("--force", action="store_true",
                    help="also submit directories that have finished")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    scripts = []
    for model_class, model_name, _, _, _ in MODELS:
        if args.model and model_class not in args.model:
            continue
        for configuration in CONFIGURATIONS:
            if args.configuration and configuration not in args.configuration:
                continue
            for modality in MODALITIES:
                if args.modality and modality not in args.modality:
                    continue
                script = HERE / model_class / model_name / configuration / modality / "train.sbatch"
                if script.exists():
                    scripts.append(script)

    if not scripts:
        sys.exit("Nothing to do: no matching train.sbatch "
                 "(write them with make_train_files.py)")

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
    print(f"\n{verb} {counts['submitted']} of {len(scripts)} jobs; "
          f"{counts['queued']} already pending or running; "
          f"{counts['finished']} finished (use --force to redo)")


if __name__ == "__main__":
    main()
