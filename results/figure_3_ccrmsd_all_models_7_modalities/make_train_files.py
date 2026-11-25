#!/usr/bin/env python3
"""Write config.json and train.sbatch into one model class's directories.

Given a model class (a top-level key of ../reduced_model_registry.json), writes,
into each <model_class>/<model_name>/<dataset_name>/ directory next to this
script (create them first with make_model_dirs.py):

    config.json    AtomGPT training config for that model on that dataset
    train.sbatch   Slurm job: train, then generate on the dataset's test split
    run/           empty; Slurm needs it to exist for the job's log

The model comes from ../reduced_model_registry.json and the dataset from
datasets/hugging_face_source/. config.json points AtomGPT at the dataset with
"alpaca_dataset_path", so the published alpaca records (instruction / input /
output) are trained on as they are: no id_prop.csv, no POSCAR files, and no
alpaca records rebuilt by atomgpt_inverse_train. Training uses the train split
and the test csv comes from the test split; a validation split, where there is
one, is only the Trainer's eval set, which is off (evaluation_strategy "no").

Only textual datasets get files: atomgpt_inverse_train does not take images.
An existing file whose content differs is left alone unless --force is given,
so hand edits survive a re-run.

    conda activate atomgpt                           # needs `datasets`
    python make_train_files.py qwen3                 # write the files
    python make_train_files.py qwen3 --dry-run       # only report
    python make_train_files.py --list                # show the available model classes
    python make_train_files.py qwen3 --dataset diffractgpt_jarvis_dft \\
        --time 7-00:00:00 --force                    # longer limit for the XRD jobs
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DEFAULT_REGISTRY = HERE.parent / "reduced_model_registry.json"
DEFAULT_DATASET_ROOT = REPO / "datasets" / "hugging_face_source"

ATOMGPT_REPO = REPO / "atomgpt"                 # the checkout the jobs import
ATOMGPT_ENV = Path("/data/ccamp104/envs/atomgpt-arm")
HF_HOME = Path("/data/ccamp104/hf_cache")

# Hyperparameters shared by every run (those of results/ir-smoke-test); the
# per-directory keys are filled in by make_config().
BASE_CONFIG = {
    "val_ratio": 0.0,
    "num_epochs": 2,
    "per_device_train_batch_size": 2,
    "gradient_accumulation_steps": 4,
    # Peak learning rate: reached after a warmup over the first 5% of the
    # training steps, then lowered steadily to zero (lr_scheduler_type).
    "learning_rate": 0.0002,
    "warmup_ratio": 0.05,
    "lora_rank": 16,
    "lora_alpha": 16,
    "optim": "adamw_8bit",
    "lr_scheduler_type": "linear",
    "seed_val": 3407,
    "logging_steps": 10,
    "save_strategy": "epoch",
    # A job that hits its time limit continues from its last epoch checkpoint
    # when it is submitted again.
    "resume_from_checkpoint": True,
    "evaluation_strategy": "no",
    "callback_samples": 0,
    "dataset_num_proc": 2,
    "max_seq_length": 2048,
    "dtype": None,
    "alpaca_prompt": "### Instruction:\n{}\n### Input:\n{}\n### Output:\n{}",
}

SBATCH = """\
#!/bin/bash
#SBATCH --job-name=cb_{prefix}
#SBATCH --partition=gpu
#SBATCH --gres=gpu:1
#SBATCH --exclude=atomgptlab03
#SBATCH --time={time}
#SBATCH --output={leaf}/run/%x_%j.out
# Train {model} on {dataset} ({modality}: {num_train} train / {num_test} test)
# with AtomGPT, then generate on the test materials. The alpaca records are read
# as they are from {dataset_dir}
# (alpaca_dataset_path in config.json); AtomGPT builds none.
# Predictions land in {leaf}/{csv_out}
set -euo pipefail
export HF_HOME={hf_home} HF_HUB_DISABLE_PROGRESS_BARS=1 TQDM_DISABLE=1
# Import AtomGPT from this repo's checkout, whatever the environment has installed.
export PYTHONPATH={atomgpt_repo}${{PYTHONPATH:+:$PYTHONPATH}}
cd {leaf}
{env}/bin/atomgpt_inverse_train --config_name {leaf}/config.json
"""


def load_classes(registry: Path) -> dict:
    data = json.loads(registry.read_text())
    return {k: v for k, v in data.items() if k != "_meta"}


def load_dataset_map(dataset_root: Path) -> dict[str, tuple[str, str]]:
    """Return {dataset name: (modality, representation)} from map.json."""
    datasets = {}
    for modality, representations in json.loads((dataset_root / "map.json").read_text()).items():
        for representation, info in representations.items():
            if info.get("exists") and info.get("name"):
                datasets[info["name"]] = (modality, representation)
    return datasets


def describe_dataset(dataset_dir: Path) -> dict:
    """Split sizes and the instruction text of an alpaca dataset on disk."""
    from datasets import load_from_disk

    ds = load_from_disk(str(dataset_dir))
    for split in ("train", "test"):
        if split not in ds:
            sys.exit(f"{dataset_dir}: no '{split}' split (found {list(ds)})")
    # AtomGPT prompts with each record's instruction; config.json records it.
    instructions = {text for split in ds.values() for text in split.unique("instruction")}
    if len(instructions) != 1:
        sys.exit(f"{dataset_dir}: expected one instruction, found {sorted(instructions)}")
    return {
        "num_train": len(ds["train"]),
        "num_test": len(ds["test"]),
        "instruction": instructions.pop(),
    }


def make_config(leaf: Path, model: dict, dataset: str, modality: str,
                dataset_dir: Path, info: dict) -> dict:
    design = model["design"]
    # GGUF registry entries cannot be fine-tuned; their full-precision repo is
    # loaded in 4-bit instead, like the bnb-4bit entries.
    repo = model["repo_id"] if design["registry_entry_trainable"] else design["full_precision_repo"]
    return {
        "alpaca_dataset_path": str(dataset_dir),
        "id_prop_path": None,
        "prefix": f"{modality}_{model['model_name']}",
        "model_name": repo,
        "load_in_4bit": True,
        "num_train": info["num_train"],
        "num_test": info["num_test"],
        "instruction": info["instruction"],
        **BASE_CONFIG,
        "output_dir": str(leaf / "run" / "outputs"),
        "model_save_path": str(leaf / "run" / "lora_model"),
        "csv_out": f"AI-AtomGen-{modality}-{dataset}-test-rmse.csv",
    }


def write(path: Path, text: str, force: bool, dry_run: bool) -> str:
    """Write text to path; return 'written', 'unchanged' or 'kept'."""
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
    ap.add_argument("model_class", nargs="?", help="model class key in the registry")
    ap.add_argument("--list", action="store_true", help="list model classes and exit")
    ap.add_argument("--dataset", action="append", metavar="NAME",
                    help="only this dataset directory name (repeatable)")
    ap.add_argument("--time", default="23:59:00", help="Slurm time limit (default: %(default)s)")
    ap.add_argument("--force", action="store_true",
                    help="overwrite existing files whose content differs")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    ap.add_argument("--dataset-root", type=Path, default=DEFAULT_DATASET_ROOT)
    args = ap.parse_args()

    classes = load_classes(args.registry)
    if args.list:
        for name, cls in classes.items():
            made = "" if (HERE / name).is_dir() else "  (no directory here yet)"
            print(f"{name:<12} {cls['type']:<7} {cls['n_models']} models{made}")
        return
    if args.model_class is None:
        ap.error("model_class is required (use --list to see the choices)")
    if args.model_class not in classes:
        sys.exit(f"Unknown model class {args.model_class!r}; choose from: {', '.join(classes)}")
    class_dir = HERE / args.model_class
    if not class_dir.is_dir():
        sys.exit(f"No {args.model_class}/ directory here; "
                 f"run `python make_model_dirs.py {args.model_class}` first")
    models = {m["model_name"]: m for m in classes[args.model_class]["models"].values()}
    dataset_root = args.dataset_root.resolve()
    dataset_map = load_dataset_map(dataset_root)

    counts = {"written": 0, "unchanged": 0, "kept": 0}
    kept, skipped, leaves, infos = [], [], 0, {}
    for model_dir in sorted(p for p in class_dir.iterdir() if p.is_dir()):
        if model_dir.name not in models:
            skipped.append(f"{model_dir.relative_to(HERE)}: not a {args.model_class} model in the registry")
            continue
        for leaf in sorted(p for p in model_dir.iterdir() if p.is_dir()):
            dataset = leaf.name
            if args.dataset and dataset not in args.dataset:
                continue
            if dataset not in dataset_map:
                skipped.append(f"{leaf.relative_to(HERE)}: not a dataset in map.json")
                continue
            modality, representation = dataset_map[dataset]
            if representation != "textual":
                skipped.append(f"{leaf.relative_to(HERE)}: {representation} dataset, "
                               "not handled by atomgpt_inverse_train")
                continue
            dataset_dir = dataset_root / dataset
            if dataset not in infos:
                infos[dataset] = describe_dataset(dataset_dir)
            config = make_config(leaf, models[model_dir.name], dataset, modality,
                                 dataset_dir, infos[dataset])
            sbatch = SBATCH.format(
                prefix=config["prefix"], time=args.time, leaf=leaf,
                model=config["model_name"], dataset=dataset, modality=modality,
                num_train=config["num_train"], num_test=config["num_test"],
                dataset_dir=dataset_dir, csv_out=config["csv_out"], hf_home=HF_HOME,
                atomgpt_repo=ATOMGPT_REPO, env=ATOMGPT_ENV,
            )
            files = {"config.json": json.dumps(config, indent=4) + "\n", "train.sbatch": sbatch}
            for name, text in files.items():
                result = write(leaf / name, text, args.force, args.dry_run)
                counts[result] += 1
                if result == "kept":
                    kept.append(str((leaf / name).relative_to(HERE)))
            if not args.dry_run:
                (leaf / "run").mkdir(exist_ok=True)
            leaves += 1

    verb = "Would write" if args.dry_run else "Wrote"
    print(f"{args.model_class}: {leaves} model/dataset directories under {class_dir}")
    print(f"{verb} {counts['written']} files; {counts['unchanged']} already up to date; "
          f"{counts['kept']} differ and were kept (use --force to overwrite)")
    for path in kept:
        print(f"  kept     {path}")
    for line in skipped:
        print(f"  skipped  {line}")
    if not leaves:
        sys.exit("Nothing to do: no matching model/dataset directories")


if __name__ == "__main__":
    main()
