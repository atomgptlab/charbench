#!/usr/bin/env python3
"""Write config.json and train.sbatch into Experiment 1 directories.

For every results/experiment_1/<class>/<model>/<configuration>/<modality>/
directory, writes config.json (AtomGPT training config with early stopping)
and train.sbatch (Slurm job that trains and generates test predictions).
Create the directories first with make_model_dirs.py.

    conda activate atomgpt                       # needs `datasets`
    python make_train_files.py                    # write all files
    python make_train_files.py --dry-run          # only report
    python make_train_files.py --model qwen3      # one model class
    python make_train_files.py --force            # overwrite existing files
    python make_train_files.py --time 7-00:00:00  # longer Slurm time limit

On the Skipjack cluster (only the Slurm lines and two paths differ; every
training setting in config.json is the same on both clusters):

    python make_train_files.py --cluster skipjack --modality stem --time 3-00:00:00
"""
import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATASET_ROOT = REPO / "datasets" / "experiment_1"
ATOMGPT_REPO = REPO / "atomgpt"
ATOMBENCH_REPO = REPO / "atombench"

# What differs between the clusters: the Slurm lines of train.sbatch, the Python
# environment and the Hugging Face cache. --env and --hf-home replace the two paths.
CLUSTERS = {
    "agpthpc": {
        "slurm_lines": ["--partition=gpu", "--gres=gpu:1",
                        "--exclude=atomgptlab03,atomgptlab05"],
        "env": "/data/ccamp104/envs/atomgpt-arm",
        "hf_home": "/data/ccamp104/hf_cache",
    },
    "skipjack": {
        "slurm_lines": ["--partition=h100", "--gres=gpu:1",
                        "--account=kchoudh2", "--qos=scavenger"],
        "env": "/weka/scratch/jhu/kchoudh2/ccamp104/envs/atomgpt-x86",
        "hf_home": "/weka/scratch/jhu/kchoudh2/ccamp104/hf_cache",
    },
}

# The model list lives in make_model_dirs.py; import it.
sys.path.insert(0, str(HERE))
from make_model_dirs import MODELS, CONFIGURATIONS, MODALITIES

BENCHMARK_DIR = HERE / "benchmark_gpu"

SBATCH = """\
#!/bin/bash
#SBATCH --job-name=cb_{prefix}
{slurm_lines}
#SBATCH --time={time}
#SBATCH --output={leaf}/run/%x_%j.out
# Experiment 1: train {model} on {modality}/{configuration}
# ({num_train} train / {num_val} val / {num_test} test)
# Early stopping: check every {es_steps} steps, patience {patience},
# score {num_val_check} validation records per check.
# Dataset: {dataset_dir}
set -euo pipefail
export HF_HOME={hf_home} HF_HUB_DISABLE_PROGRESS_BARS=1 TQDM_DISABLE=1
export PYTHONPATH={atomgpt_repo}:{atombench_repo}${{PYTHONPATH:+:$PYTHONPATH}}
cd {leaf}
{env}/bin/atomgpt_inverse_train --config_name {leaf}/config.json
"""


def dataset_info(dataset_dir: Path) -> dict:
    """Split sizes and instruction text from an alpaca dataset on disk."""
    from datasets import load_from_disk

    ds = load_from_disk(str(dataset_dir))
    for split in ("train", "validation", "test"):
        if split not in ds:
            sys.exit(f"{dataset_dir}: no '{split}' split (found {list(ds)})")
    instructions = {text for s in ds.values() for text in s.unique("instruction")}
    if len(instructions) != 1:
        sys.exit(f"{dataset_dir}: expected one instruction, found {sorted(instructions)}")
    return {
        "num_train": len(ds["train"]),
        "num_val": len(ds["validation"]),
        "num_test": len(ds["test"]),
        "instruction": instructions.pop(),
    }


def load_benchmark_settings(model_name: str) -> dict:
    """Read the per-model settings written by benchmark_gpu.py."""
    path = BENCHMARK_DIR / model_name / "settings.json"
    if not path.exists():
        sys.exit(f"No benchmark settings for {model_name}: {path}")
    return json.loads(path.read_text())


def make_config(leaf: Path, repo_id: str, model_name: str, modality: str,
                configuration: str, dataset_dir: Path, info: dict,
                trust_remote_code: bool, settings: dict) -> dict:
    effective_batch = (settings["per_device_train_batch_size"]
                       * settings["gradient_accumulation_steps"])
    steps_per_epoch = math.ceil(info["num_train"] / effective_batch)
    es_steps = max(1, round(steps_per_epoch / 2))
    warmup_steps = max(1, round(steps_per_epoch * 0.10))

    config = {
        "alpaca_dataset_path": str(dataset_dir),
        "id_prop_path": None,
        "prefix": f"{modality}_{configuration}_{model_name}",
        "model_name": repo_id,
        "load_in_4bit": True,
        "num_train": info["num_train"],
        "num_val": info["num_val"],
        "num_test": info["num_test"],
        "instruction": info["instruction"],
        # Training hyperparameters (from GPU benchmark)
        "val_ratio": 0.0,
        "num_epochs": 50,
        "per_device_train_batch_size": settings["per_device_train_batch_size"],
        "gradient_accumulation_steps": settings["gradient_accumulation_steps"],
        "learning_rate": settings["learning_rate"],
        "gen_batch_size": settings["gen_batch_size"],
        "warmup_steps": warmup_steps,
        "lora_rank": 16,
        "lora_alpha": 16,
        "optim": "adamw_8bit",
        "lr_scheduler_type": "linear",
        "seed_val": 676767,
        "logging_steps": 10,
        "save_strategy": "epoch",
        "resume_from_checkpoint": True,
        "evaluation_strategy": "no",
        "callback_samples": 0,
        "dataset_num_proc": 2,
        "max_seq_length": 2048,
        "dtype": None,
        "alpaca_prompt": "### Instruction:\n{}\n### Input:\n{}\n### Output:\n{}",
        # Early stopping
        "early_stopping": True,
        "early_stopping_strategy": "steps",
        "early_stopping_steps": es_steps,
        "early_stopping_patience": 4,
        "early_stopping_min_delta": 0.0,
        "early_stopping_num_val": 50,
        "early_stopping_min_valid_fraction": 0.5,
        # Output paths
        "output_dir": str(leaf / "run" / "outputs"),
        "model_save_path": str(leaf / "run" / "lora_model"),
        "csv_out": f"AI-AtomGen-{modality}-{configuration}-test-rmse.csv",
    }
    if trust_remote_code:
        config["trust_remote_code"] = True
    return config


def write_file(path: Path, text: str, force: bool, dry_run: bool) -> str:
    if path.exists():
        if path.read_text() == text:
            return "unchanged"
        if not force:
            return "kept"
    if not dry_run:
        path.write_text(text)
    return "written"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--model", action="append", metavar="CLASS",
                    help="only this model class (repeatable)")
    ap.add_argument("--configuration", action="append", metavar="NAME",
                    help="only this configuration (repeatable)")
    ap.add_argument("--modality", action="append", metavar="NAME",
                    help="only this modality (repeatable)")
    ap.add_argument("--cluster", choices=list(CLUSTERS), default="agpthpc",
                    help="which cluster the jobs run on (default: %(default)s)")
    ap.add_argument("--env", metavar="PATH",
                    help="Python environment (default: the cluster's)")
    ap.add_argument("--hf-home", metavar="PATH",
                    help="Hugging Face cache (default: the cluster's)")
    ap.add_argument("--sbatch-line", action="append", default=[], metavar="OPTION",
                    help="one more #SBATCH line, for example --mem=64G (repeatable)")
    ap.add_argument("--time", default="23:59:00",
                    help="Slurm time limit (default: %(default)s)")
    ap.add_argument("--force", action="store_true",
                    help="overwrite existing files whose content differs")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cluster = CLUSTERS[args.cluster]
    slurm_lines = "\n".join(f"#SBATCH {option}"
                            for option in cluster["slurm_lines"] + args.sbatch_line)
    env = Path(args.env or cluster["env"])
    hf_home = Path(args.hf_home or cluster["hf_home"])

    counts = {"written": 0, "unchanged": 0, "kept": 0, "finished": 0}
    kept_files = []
    info_cache = {}
    settings_cache = {}
    leaves = 0

    for model_class, model_name, repo_id, _, trust_remote_code in MODELS:
        if args.model and model_class not in args.model:
            continue

        # Load per-model benchmark settings once.
        if model_name not in settings_cache:
            settings_cache[model_name] = load_benchmark_settings(model_name)
        settings = settings_cache[model_name]

        for configuration in CONFIGURATIONS:
            if args.configuration and configuration not in args.configuration:
                continue
            for modality in MODALITIES:
                if args.modality and modality not in args.modality:
                    continue
                leaf = HERE / model_class / model_name / configuration / modality
                if not leaf.is_dir():
                    print(f"  skip  {leaf.relative_to(HERE)}: directory does not exist")
                    continue

                # Skip finished runs so they keep the config they were run with.
                if (leaf / "timing.json").exists():
                    counts["finished"] += 1
                    continue

                dataset_dir = DATASET_ROOT / modality / configuration
                if not dataset_dir.is_dir():
                    sys.exit(f"Dataset not found: {dataset_dir}")

                cache_key = f"{modality}/{configuration}"
                if cache_key not in info_cache:
                    info_cache[cache_key] = dataset_info(dataset_dir)
                info = info_cache[cache_key]

                config = make_config(leaf, repo_id, model_name, modality,
                                     configuration, dataset_dir, info,
                                     trust_remote_code, settings)
                es_steps = config["early_stopping_steps"]
                sbatch = SBATCH.format(
                    prefix=config["prefix"], slurm_lines=slurm_lines,
                    time=args.time, leaf=leaf,
                    model=repo_id, modality=modality, configuration=configuration,
                    num_train=info["num_train"], num_val=info["num_val"],
                    num_test=info["num_test"], es_steps=es_steps,
                    patience=config["early_stopping_patience"],
                    num_val_check=config["early_stopping_num_val"],
                    dataset_dir=dataset_dir, hf_home=hf_home,
                    atomgpt_repo=ATOMGPT_REPO, atombench_repo=ATOMBENCH_REPO,
                    env=env,
                )
                files = {
                    "config.json": json.dumps(config, indent=4) + "\n",
                    "train.sbatch": sbatch,
                }
                for name, text in files.items():
                    result = write_file(leaf / name, text, args.force, args.dry_run)
                    counts[result] += 1
                    if result == "kept":
                        kept_files.append(str((leaf / name).relative_to(HERE)))
                if not args.dry_run:
                    (leaf / "run").mkdir(exist_ok=True)
                leaves += 1

    verb = "Would write" if args.dry_run else "Wrote"
    print(f"\n{leaves} directories processed; {counts['finished']} finished runs skipped")
    print(f"{verb} {counts['written']} files; {counts['unchanged']} already up to date; "
          f"{counts['kept']} differ and were kept (use --force to overwrite)")
    for path in kept_files:
        print(f"  kept  {path}")


if __name__ == "__main__":
    main()
