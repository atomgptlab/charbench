#!/usr/bin/env python3
"""Monitor Experiment 1 training job progress and detect errors.

Scans all 308 run directories and reports status by model, modality, and
configuration. Detects common failure patterns in SLURM output logs.

    python monitor_jobs.py                # full status report
    python monitor_jobs.py --errors       # only show errors
    python monitor_jobs.py --summary      # compact one-line summary
    python monitor_jobs.py --model qwen3  # filter by model class
    python monitor_jobs.py --tail 5       # show last N lines of each error log
"""
import argparse
import csv
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_model_dirs import MODELS, CONFIGURATIONS, MODALITIES

HERE = Path(__file__).resolve().parent
JOB_NAME_RE = re.compile(r"^#SBATCH\s+--job-name=(\S+)", re.M)
csv.field_size_limit(sys.maxsize)

ERROR_PATTERNS = [
    (re.compile(r"pydantic_core.*ValidationError.*\n.*Extra inputs are not permitted", re.M),
     "pydantic_extra_field"),
    (re.compile(r"CUDA out of memory|OutOfMemoryError", re.I),
     "oom"),
    (re.compile(r"atombench.*Install it.*PYTHONPATH|ImportError.*atombench", re.I),
     "atombench_missing"),
    (re.compile(r"KeyError:", re.I),
     "key_error"),
    (re.compile(r"RuntimeError:", re.I),
     "runtime_error"),
    (re.compile(r"FileNotFoundError:", re.I),
     "file_not_found"),
    (re.compile(r"ModuleNotFoundError:|ImportError:", re.I),
     "import_error"),
    (re.compile(r"torch.*dtype.*mismatch|expected.*same dtype", re.I),
     "dtype_mismatch"),
    (re.compile(r"Traceback \(most recent call last\)", re.M),
     "traceback"),
]


def queued_jobs() -> dict[str, str]:
    """Map job_name -> state for all user jobs in the queue."""
    try:
        out = subprocess.run(
            ["squeue", "--me", "-h", "-o", "%j %T"],
            check=True, capture_output=True, text=True,
        ).stdout
    except (subprocess.CalledProcessError, FileNotFoundError):
        return {}
    result = {}
    for line in out.strip().splitlines():
        parts = line.split()
        if len(parts) == 2:
            result[parts[0]] = parts[1]
    return result


def data_rows(path: Path) -> int:
    if not path.exists():
        return 0
    try:
        with path.open(newline="") as f:
            return max(sum(1 for _ in csv.reader(f)) - 1, 0)
    except Exception:
        return 0


def latest_log(leaf: Path) -> Path | None:
    """Find the most recent .out file in the run/ subdirectory."""
    run_dir = leaf / "run"
    if not run_dir.is_dir():
        return None
    logs = sorted(run_dir.glob("*.out"), key=lambda p: p.stat().st_mtime)
    return logs[-1] if logs else None


def classify_error(log_path: Path) -> tuple[str, str]:
    """Read a log file and return (error_type, detail_line)."""
    try:
        text = log_path.read_text(errors="replace")
    except Exception:
        return ("unreadable", "")
    for pattern, label in ERROR_PATTERNS:
        if pattern.search(text):
            lines = text.strip().splitlines()
            detail = lines[-1] if lines else ""
            return (label, detail)
    return ("unknown", "")


def run_status(leaf: Path, queued: dict[str, str]) -> dict:
    """Determine the status of a single run directory."""
    config = json.loads((leaf / "config.json").read_text())
    csv_name = Path(config["csv_out"]).name
    predictions = leaf / csv_name
    misses = predictions.with_suffix(".misses.csv")
    written = data_rows(predictions) + data_rows(misses)
    expected = config["num_test"]

    sbatch = leaf / "train.sbatch"
    job_name = ""
    if sbatch.exists():
        m = JOB_NAME_RE.search(sbatch.read_text())
        if m:
            job_name = m.group(1)

    if written >= expected:
        info = {"status": "completed", "written": written, "expected": expected,
                "job_name": job_name}
        timing_file = leaf / "timing.json"
        if timing_file.exists():
            try:
                info["timing"] = json.loads(timing_file.read_text())
            except Exception:
                pass
        return info

    if job_name in queued:
        return {"status": queued[job_name].lower(), "written": written,
                "expected": expected, "job_name": job_name}

    log = latest_log(leaf)
    if log is not None:
        error_type, detail = classify_error(log)
        return {"status": "failed", "error_type": error_type, "detail": detail,
                "log": str(log), "written": written, "expected": expected,
                "job_name": job_name}

    return {"status": "not_started", "written": written, "expected": expected,
            "job_name": job_name}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--model", action="append", metavar="CLASS",
                    help="filter by model class (repeatable)")
    ap.add_argument("--modality", action="append", metavar="NAME",
                    help="filter by modality (repeatable)")
    ap.add_argument("--configuration", action="append", metavar="NAME",
                    help="filter by configuration (repeatable)")
    ap.add_argument("--errors", action="store_true",
                    help="only show failed runs")
    ap.add_argument("--summary", action="store_true",
                    help="compact one-line summary only")
    ap.add_argument("--tail", type=int, default=0, metavar="N",
                    help="show last N lines of each error log")
    ap.add_argument("--by-error", action="store_true",
                    help="group failed runs by error type")
    ap.add_argument("--timing", action="store_true",
                    help="show timing summary for completed runs")
    args = ap.parse_args()

    queued = queued_jobs()
    statuses = []
    status_counts = Counter()
    error_counts = Counter()
    errors_by_type = defaultdict(list)
    by_model = defaultdict(Counter)
    by_modality = defaultdict(Counter)
    by_config = defaultdict(Counter)

    for model_class, model_name, _, _, _ in MODELS:
        if args.model and model_class not in args.model:
            continue
        for configuration in CONFIGURATIONS:
            if args.configuration and configuration not in args.configuration:
                continue
            for modality in MODALITIES:
                if args.modality and modality not in args.modality:
                    continue
                leaf = HERE / model_class / model_name / configuration / modality
                if not leaf.is_dir():
                    continue

                info = run_status(leaf, queued)
                info["model_class"] = model_class
                info["model_name"] = model_name
                info["configuration"] = configuration
                info["modality"] = modality
                info["label"] = f"{model_class}/{model_name}/{configuration}/{modality}"
                statuses.append(info)

                s = info["status"]
                status_counts[s] += 1
                by_model[model_class][s] += 1
                by_modality[modality][s] += 1
                by_config[configuration][s] += 1

                if s == "failed":
                    et = info.get("error_type", "unknown")
                    error_counts[et] += 1
                    errors_by_type[et].append(info)

    total = len(statuses)
    if total == 0:
        print("No matching run directories found.")
        return

    # One-line summary
    parts = []
    for s in ["completed", "running", "pending", "failed", "not_started"]:
        if status_counts[s]:
            parts.append(f"{status_counts[s]} {s}")
    summary = f"{total} runs: {', '.join(parts)}"
    print(summary)

    if args.summary:
        return

    # Status breakdown by dimension
    print(f"\n{'='*60}")
    print("BY MODEL CLASS:")
    for mc in sorted(by_model):
        c = by_model[mc]
        t = sum(c.values())
        line = f"  {mc:20s} ({t:3d}): "
        line += ", ".join(f"{c[s]} {s}" for s in
                         ["completed", "running", "pending", "failed", "not_started"]
                         if c[s])
        print(line)

    print(f"\nBY MODALITY:")
    for mod in MODALITIES:
        if mod not in by_modality:
            continue
        c = by_modality[mod]
        t = sum(c.values())
        line = f"  {mod:20s} ({t:3d}): "
        line += ", ".join(f"{c[s]} {s}" for s in
                         ["completed", "running", "pending", "failed", "not_started"]
                         if c[s])
        print(line)

    print(f"\nBY CONFIGURATION:")
    for cfg in CONFIGURATIONS:
        if cfg not in by_config:
            continue
        c = by_config[cfg]
        t = sum(c.values())
        line = f"  {cfg:20s} ({t:3d}): "
        line += ", ".join(f"{c[s]} {s}" for s in
                         ["completed", "running", "pending", "failed", "not_started"]
                         if c[s])
        print(line)

    # Error summary
    if error_counts:
        print(f"\n{'='*60}")
        print("ERROR TYPES:")
        for et, count in error_counts.most_common():
            print(f"  {et:30s} {count:4d} runs")
            if args.by_error:
                for info in errors_by_type[et][:5]:
                    print(f"    {info['label']}")
                    if info.get("detail"):
                        print(f"      {info['detail'][:120]}")
                if len(errors_by_type[et]) > 5:
                    print(f"    ... and {len(errors_by_type[et]) - 5} more")

    # Detailed error listing
    if args.errors or args.tail:
        failed = [s for s in statuses if s["status"] == "failed"]
        if not failed:
            print("\nNo failed runs.")
        else:
            print(f"\n{'='*60}")
            print(f"FAILED RUNS ({len(failed)}):")
            for info in failed:
                print(f"\n  {info['label']}")
                print(f"    error: {info.get('error_type', 'unknown')}")
                if info.get("detail"):
                    print(f"    detail: {info['detail'][:200]}")
                if args.tail and info.get("log"):
                    log_path = Path(info["log"])
                    if log_path.exists():
                        lines = log_path.read_text(errors="replace").strip().splitlines()
                        tail = lines[-args.tail:]
                        print(f"    log ({log_path.name}):")
                        for line in tail:
                            print(f"      {line[:150]}")

    # Timing summary
    if args.timing:
        completed = [s for s in statuses if s["status"] == "completed" and "timing" in s]
        if not completed:
            print("\nNo completed runs with timing data.")
        else:
            print(f"\n{'='*60}")
            print(f"TIMING ({len(completed)} completed runs with timing.json):")
            total_train = sum(s["timing"].get("train_seconds", 0) for s in completed)
            total_val = sum(s["timing"].get("validation_seconds", 0) for s in completed)
            total_inf = sum(s["timing"].get("inference_seconds", 0) for s in completed)
            print(f"  Total training:    {total_train/3600:8.1f} h")
            print(f"  Total validation:  {total_val/3600:8.1f} h")
            print(f"  Total inference:   {total_inf/3600:8.1f} h")
            print(f"\n  {'label':60s} {'train':>8s} {'val':>8s} {'infer':>8s}")
            print(f"  {'-'*60} {'-'*8} {'-'*8} {'-'*8}")
            for s in sorted(completed, key=lambda x: x["label"]):
                t = s["timing"]
                train_h = t.get("train_seconds", 0) / 3600
                val_h = t.get("validation_seconds", 0) / 3600
                inf_h = t.get("inference_seconds", 0) / 3600
                print(f"  {s['label']:60s} {train_h:7.2f}h {val_h:7.2f}h {inf_h:7.2f}h")


if __name__ == "__main__":
    main()
