#!/usr/bin/env python3
"""Submit the Experiment 2 jobs to Slurm.

    python submit_jobs.py                 # the 56 runs
    python submit_jobs.py --reduced-set   # the quick check
    python submit_jobs.py --dry-run       # only say what would be submitted

Safe to run again. A run is skipped when it has finished (samples/summary.json
exists) or its job is already in the queue. A run whose Experiment 1 training
job is still in the queue is submitted so that it starts only after that
training job has ended successfully.
"""
import argparse
import subprocess

from runs import all_runs


def queued_jobs():
    """Job name -> job id, for this user's jobs in the queue."""
    out = subprocess.run(["squeue", "--me", "-h", "-o", "%j %i"],
                         check=True, capture_output=True, text=True).stdout
    return dict(line.split() for line in out.splitlines())


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--reduced-set", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    queued = queued_jobs()
    submitted = 0
    for run in all_runs(reduced_set=args.reduced_set):
        name = run["job_name"]
        if (run["dir"] / "samples" / "summary.json").exists():
            print("finished, skipped:", name)
            continue
        if name in queued:
            print("already in the queue, skipped:", name)
            continue
        command = ["sbatch", "--parsable"]
        note = ""
        if run["training_job_name"] in queued:
            training_job = queued[run["training_job_name"]]
            command.append(f"--dependency=afterok:{training_job}")
            note = f" (starts after training job {training_job})"
        elif not run["trained_weights"].exists():
            print("NOT SUBMITTED, no trained weights and no training job in the queue:", name)
            continue
        command.append(str(run["dir"] / "sample.sbatch"))
        if args.dry_run:
            print("would submit:", name + note)
        else:
            job_id = subprocess.run(command, check=True, capture_output=True,
                                    text=True).stdout.strip()
            print("submitted", job_id, name + note)
        submitted += 1
    print(f"{'Would submit' if args.dry_run else 'Submitted'} {submitted} jobs")


if __name__ == "__main__":
    main()
