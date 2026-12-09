#!/usr/bin/env python3
"""Make the run directories of Experiment 3 and write config.json and train.sbatch into each.

The runs are listed in runs.py. The datasets must exist first (datasets/experiment_3/make_datasets.py).

    conda activate atomgpt                       # needs `datasets`
    python make_train_files.py                    # write all files
    python make_train_files.py --dry-run          # only report
    python make_train_files.py --force            # overwrite files whose content differs

Text runs (llm_text, vlm_text) train with AtomGPT's text trainer (inverse_models.py), the
same as Experiment 1. Image runs (vlm_image) train with its vision trainer
(inverse_vision.py), which uses the same prompt with the image in front of it.

Every run has the same settings, so that the three arms of a pair differ only in the
model or in how the signal is given. They are Experiment 1's settings at batch 2: the
learning rate follows Experiment 1's square-root rule (2e-4 at batch 8, so 1e-4 at
batch 2), the warmup is 10% of an epoch, and early stopping checks every half epoch.
Batch 2 is used because the new models were not measured on these GPUs.
"""
import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from runs import REPO, all_runs  # noqa: E402

# The AtomGPT checkout of Experiment 3 (branch experiment-3-vision), so that the
# Experiment 1 jobs keep using the unchanged one in the repository.
ATOMGPT = Path("/data/ccamp104/repositories/atomgpt-experiment-3")
ATOMBENCH = REPO / "atombench"
# The Experiment 1 environment with a newer transformers on top, for Qwen3-VL (build_env.sbatch).
ENV = Path("/data/ccamp104/envs/atomgpt-arm-exp3")
HF_HOME = Path("/data/ccamp104/hf_cache")

BATCH_SIZE = 2
LEARNING_RATE = 1e-4
GEN_BATCH_SIZE = 8

SBATCH = """\
#!/bin/bash
#SBATCH --job-name={job_name}
#SBATCH --partition=gpu
#SBATCH --gres=gpu:1
#SBATCH --exclude=atomgptlab03
#SBATCH --time={time}
#SBATCH --output={leaf}/run/%x_%j.out
# Experiment 3: {arm} run of {model} on {modality}/{configuration}
# ({num_train} train / {num_val} val / {num_test} test). Dataset: {dataset}
set -euo pipefail
export HF_HOME={hf_home} HF_HUB_DISABLE_PROGRESS_BARS=1 TQDM_DISABLE=1
export PYTHONPATH={atomgpt}:{atombench}${{PYTHONPATH:+:$PYTHONPATH}}
cd {leaf}
{env}/bin/python -m atomgpt.inverse_models.{trainer} --config_name {leaf}/config.json
"""


def dataset_info(dataset_dir):
    """Split sizes and instruction text of a dataset on disk."""
    from datasets import load_from_disk

    dataset = load_from_disk(str(dataset_dir))
    instructions = set(dataset["train"].unique("instruction"))
    if len(instructions) != 1:
        sys.exit(f"{dataset_dir}: expected one instruction, found {sorted(instructions)}")
    return {
        "num_train": len(dataset["train"]),
        "num_val": len(dataset["validation"]),
        "num_test": len(dataset["test"]),
        "instruction": instructions.pop(),
    }


def shared_settings(run, info):
    steps_per_epoch = math.ceil(info["num_train"] / BATCH_SIZE)
    leaf = run["leaf"]
    return {
        "alpaca_dataset_path": str(run["dataset"]),
        "model_name": run["model"],
        "load_in_4bit": True,
        "num_train": info["num_train"],
        "num_val": info["num_val"],
        "num_test": info["num_test"],
        "num_epochs": 50,
        "per_device_train_batch_size": BATCH_SIZE,
        "gradient_accumulation_steps": 1,
        "learning_rate": LEARNING_RATE,
        "gen_batch_size": GEN_BATCH_SIZE,
        "warmup_steps": max(1, round(steps_per_epoch * 0.10)),
        "lora_rank": 16,
        "lora_alpha": 16,
        "optim": "adamw_8bit",
        "lr_scheduler_type": "linear",
        "seed_val": 676767,
        "logging_steps": 10,
        "save_strategy": "epoch",
        "resume_from_checkpoint": True,
        "alpaca_prompt": "### Instruction:\n{}\n### Input:\n{}\n### Output:\n{}",
        "early_stopping": True,
        "early_stopping_strategy": "steps",
        "early_stopping_steps": max(1, round(steps_per_epoch / 2)),
        "early_stopping_patience": 4,
        "early_stopping_min_delta": 0.0,
        "early_stopping_num_val": 50,
        "early_stopping_min_valid_fraction": 0.5,
        "output_dir": str(leaf / "run" / "outputs"),
        "model_save_path": str(leaf / "run" / "lora_model"),
        "csv_out": f"AI-AtomGen-{run['modality']}-{run['configuration']}-test-rmse.csv",
    }


def make_config(run, info):
    config = shared_settings(run, info)
    if run["representation"] == "text":
        # The keys of TrainingPropConfig (inverse_models.py), as in Experiment 1.
        config.update({
            "id_prop_path": None,
            "prefix": job_name(run),
            "instruction": info["instruction"],
            "val_ratio": 0.0,
            "evaluation_strategy": "no",
            "callback_samples": 0,
            "dataset_num_proc": 2,
            "max_seq_length": 2048,
            "dtype": None,
        })
    else:
        # The keys of TrainingVisionConfig (inverse_vision.py). LoRA goes on the same
        # layers as for the text models (attention and MLP of the language model);
        # the vision encoder is not trained.
        config.update({
            "weight_decay": 0.0,  # the text trainer's value
            "report_to": "none",
            "finetune_vision_layers": False,
            "finetune_language_layers": True,
            "finetune_attention_modules": True,
            "finetune_mlp_modules": True,
        })
    return config


def job_name(run):
    return f"cb3_{run['pair']}_{run['arm']}_{run['modality']}_{run['configuration']}"


def write_file(path, text, force, dry_run):
    if path.exists():
        if path.read_text() == text:
            return "unchanged"
        if not force:
            return "kept"
    if not dry_run:
        path.write_text(text)
    return "written"


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--time", default="23:59:00", help="Slurm time limit (default: %(default)s)")
    parser.add_argument("--force", action="store_true", help="overwrite existing files whose content differs")
    parser.add_argument("--dry-run", action="store_true")
    arguments = parser.parse_args()

    counts = {"written": 0, "unchanged": 0, "kept": 0, "finished": 0}
    infos = {}
    runs = all_runs()
    for run in runs:
        leaf = run["leaf"]
        if (leaf / "timing.json").exists():
            counts["finished"] += 1  # a finished run keeps the config it ran with
            continue
        if not (run["dataset"] / "dataset_dict.json").exists():
            sys.exit(f"Dataset not found: {run['dataset']} (run datasets/experiment_3/make_datasets.sbatch first)")
        if run["dataset"] not in infos:
            infos[run["dataset"]] = dataset_info(run["dataset"])
        info = infos[run["dataset"]]

        config = make_config(run, info)
        sbatch = SBATCH.format(
            job_name=job_name(run), time=arguments.time, leaf=leaf, arm=run["arm"], model=run["model"],
            modality=run["modality"], configuration=run["configuration"], dataset=run["dataset"],
            num_train=info["num_train"], num_val=info["num_val"], num_test=info["num_test"],
            hf_home=HF_HOME, atomgpt=ATOMGPT, atombench=ATOMBENCH, env=ENV,
            trainer="inverse_models" if run["representation"] == "text" else "inverse_vision",
        )
        if not arguments.dry_run:
            (leaf / "run").mkdir(parents=True, exist_ok=True)
        for name, text in {"config.json": json.dumps(config, indent=4) + "\n", "train.sbatch": sbatch}.items():
            result = write_file(leaf / name, text, arguments.force, arguments.dry_run)
            counts[result] += 1
            if result == "kept":
                print(f"  kept  {(leaf / name).relative_to(HERE)} (differs; use --force to overwrite)")

    verb = "Would write" if arguments.dry_run else "Wrote"
    print(f"\n{len(runs)} runs; {counts['finished']} finished runs skipped")
    print(f"{verb} {counts['written']} files; {counts['unchanged']} already up to date; {counts['kept']} kept")


if __name__ == "__main__":
    main()
