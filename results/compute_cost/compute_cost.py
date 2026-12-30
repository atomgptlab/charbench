#!/usr/bin/env python3
"""Total GPU time of the fine-tuning runs and of the sampling runs.

    python3 compute_cost.py      # on the login node; writes compute_cost.json

Every job ran on one GPU, so one hour of a job is one GPU hour.

A run that stopped (time limit, cancellation, crash) and was resumed from a
checkpoint has a timing.json that describes its last job only. For such a run
the Slurm Elapsed time of the earlier jobs it resumed from is added to the
training time. Jobs whose work was thrown away (the next job started again from
the beginning) are not part of the totals. They are summed separately.

The numbers of the Slurm jobs come from the log files in each run directory.
Only the standard library and the sacct command are needed.
"""
import getpass
import json
import re
import statistics
import subprocess
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[1]
OUTPUT = Path(__file__).resolve().parent / "compute_cost.json"
EXPECTED_RUNS = {"experiment_1": 288, "experiment_3": 240}
# A failed job shorter than this made no checkpoint that a later job used.
SHORT_JOB_SECONDS = 600
# The job after each of these was killed before its "Resuming from checkpoint"
# line reached the log. The dates of the checkpoint files and of the validation
# checks show that it did resume from the job listed here (all Gemma 3 12B:
# formula_signal/raman, formula_signal/xrd, formula_signal_spg/edos).
RESUMED_BUT_NOT_LOGGED = {"25089", "25093", "25690"}


def read_accounting():
    """Job number -> (state, elapsed seconds, elapsed seconds of the last start).

    Slurm restarts a job under the same number after a node failure. -D lists
    every start, and the elapsed time is summed over all of them.
    """
    text = subprocess.check_output(
        ["sacct", "-u", getpass.getuser(), "-S", "2026-11-01", "-D", "-X", "-n", "-P",
         "-o", "JobID,State,ElapsedRaw"], text=True)
    jobs = {}
    for line in text.splitlines():
        job, state, seconds = line.split("|")
        total = jobs.get(job, (None, 0, 0))[1] + int(seconds)
        jobs[job] = (state.split()[0], total, int(seconds))
    return jobs


def logs_of(directory):
    """The Slurm logs of one run as (job number, path), oldest first."""
    found = []
    for path in directory.glob("*.out"):
        match = re.search(r"_(\d+)\.out$", path.name)
        if match:
            found.append((int(match.group(1)), path))
    return [(str(number), path) for number, path in sorted(found)]


def resumed_from_checkpoint(log):
    lines = re.findall(r"Resuming from checkpoint: (.*)",
                       log.read_text(errors="replace"))
    return bool(lines) and lines[-1].strip() != "None"


def read_run(directory, jobs):
    """One finished fine-tuning run."""
    timing = json.loads((directory / "timing.json").read_text())
    logs = logs_of(directory / "run")
    last_job, last_log = logs[-1]
    chain = [last_job]
    resumed = resumed_from_checkpoint(last_log)
    for job, log in reversed(logs[:-1]):
        if not resumed and job not in RESUMED_BUT_NOT_LOGGED:
            break
        if jobs[job][1] < SHORT_JOB_SECONDS:
            continue
        chain.append(job)
        resumed = resumed_from_checkpoint(log)

    problems = []
    state, job_elapsed, last_elapsed = jobs[last_job]
    timed = timing["train_seconds"] + timing["inference_seconds"]
    if state != "COMPLETED":
        problems.append(f"the last job {last_job} has state {state}")
    if not 0 <= last_elapsed - timed <= 900:
        problems.append(f"timing.json has {timed:.0f} s but job {last_job} "
                        f"took {last_elapsed} s")
    # A job that Slurm restarted resumes its own checkpoint.
    if resumed and job_elapsed == last_elapsed:
        problems.append("the first job of the chain also resumed a checkpoint")

    # Earlier jobs, and earlier starts of the last job if it was restarted.
    earlier = sum(jobs[job][1] for job in chain[1:]) + job_elapsed - last_elapsed
    training = timing["train_seconds"] + earlier
    generation = timing["inference_seconds"]
    return {
        "run": str(directory.relative_to(RESULTS)),
        "training_seconds": training,
        "generation_seconds": generation,
        "total_seconds": training + generation,
        "slurm_elapsed_seconds_of_chain": sum(jobs[job][1] for job in chain),
        "slurm_elapsed_seconds_of_all_jobs": sum(jobs[job][1] for job, _ in logs),
        "resumed": earlier > 0,
        "jobs_in_chain": list(reversed(chain)),
        "all_jobs": [job for job, _ in logs],
        "last_job_elapsed_minus_timing_seconds": round(last_elapsed - timed, 2),
        "problems": problems,
    }


def hours(runs):
    """Sums over a list of runs, in hours."""
    def total(key):
        return round(sum(run[key] for run in runs) / 3600, 2)
    return {
        "runs": len(runs),
        "resumed_runs": sum(run["resumed"] for run in runs),
        "training_hours": total("training_seconds"),
        "generation_hours": total("generation_seconds"),
        "total_hours": total("total_seconds"),
        "total_gpu_days": round(sum(r["total_seconds"] for r in runs) / 86400, 2),
        "slurm_hours_of_chain": total("slurm_elapsed_seconds_of_chain"),
        "slurm_hours_of_all_jobs": total("slurm_elapsed_seconds_of_all_jobs"),
    }


def sampling(pattern, jobs):
    """Slurm time of the sampling runs whose directories match the pattern."""
    directories = [d for d in sorted(RESULTS.glob(pattern))
                   if (d / "samples" / "summary.json").exists()]
    used = [job for d in directories for job, _ in logs_of(d)]
    completed = [job for job in used if jobs[job][0] == "COMPLETED"]
    return {
        "runs": len(directories),
        "jobs": len(used),
        "completed_jobs": len(completed),
        "slurm_hours_of_all_jobs": round(sum(jobs[j][1] for j in used) / 3600, 2),
        "obtained_from": "Slurm ElapsedRaw of the jobs whose logs are in each "
                         "run directory (includes loading the model)",
    }


def main():
    jobs = read_accounting()
    report = {"runs_found": {}, "runs_with_timing_file": {}}
    everything = []
    for experiment, pattern in [("experiment_1", "experiment_1/*/*/*/*"),
                                ("experiment_3", "experiment_3/*/*/*/*")]:
        finished = [d for d in sorted(RESULTS.glob(pattern))
                    if (d / "atombench_metrics.json").exists()]
        timed = [d for d in finished if (d / "timing.json").exists()]
        report["runs_found"][experiment] = len(finished)
        report["runs_with_timing_file"][experiment] = len(timed)
        assert len(finished) == EXPECTED_RUNS[experiment], (experiment, len(finished))
        runs = [read_run(d, jobs) for d in timed]
        report[experiment] = hours(runs)
        report[experiment]["missing_timing_file"] = [
            str(d.relative_to(RESULTS)) for d in finished if d not in timed]
        everything += runs

    report["all_fine_tuning_runs"] = hours(everything)

    models = {}
    for run in everything:
        parts = run["run"].split("/")
        # experiment_1/<family>/<model>/... and experiment_3/<pair>/<arm>/...
        name = f"{parts[0]}/{parts[1]}/{parts[2]}"
        models.setdefault(name, []).append(run)
    report["per_model"] = {name: hours(runs) for name, runs in sorted(models.items())}

    ordered = sorted(everything, key=lambda run: run["total_seconds"])
    report["shortest_run"] = ordered[0]
    report["median_run_hours"] = round(
        statistics.median(run["total_seconds"] for run in ordered) / 3600, 2)
    report["longest_run"] = ordered[-1]
    report["runs_with_problems"] = [r for r in everything if r["problems"]]

    report["sampling_experiment_2"] = sampling("experiment_2/qwen3/*/*/*", jobs)
    extra = sampling("experiment_2/gemma-3/*/*/*", jobs)
    for key in ["runs", "jobs", "completed_jobs", "slurm_hours_of_all_jobs"]:
        report["sampling_experiment_2"][key] = round(
            report["sampling_experiment_2"][key] + extra[key], 2)
    report["sampling_experiment_2_images"] = sampling("experiment_2_images/*/*", jobs)
    report["every_run"] = everything
    OUTPUT.write_text(json.dumps(report, indent=4) + "\n")

    for key, value in report.items():
        if key not in ("every_run", "per_model", "runs_with_problems"):
            print(key, value)
    print("runs with problems:", len(report["runs_with_problems"]))
    for run in report["runs_with_problems"]:
        print("  ", run["run"], run["problems"])


if __name__ == "__main__":
    main()
