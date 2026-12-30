#!/usr/bin/env python
"""Fine-tune a language model on one CharacterizationBench dataset and write
JARVIS-Leaderboard files, starting from Hugging Face.

Steps
  1. download one configuration of the dataset knc6/characterizationbench
     (train, validation and test splits) and save it where AtomGPT reads it;
  2. write the AtomGPT config.json with the settings of the paper
     (QLoRA r = 16, alpha = 16, AdamW 8-bit, up to 50 epochs, early stopping
     on 50 validation records every half epoch with patience 4);
  3. run `atomgpt_inverse_train`, which downloads the base model from
     Hugging Face, fine-tunes it and generates a structure for every test
     material (greedy decoding);
  4. convert the predictions into the seven files of the JARVIS-Leaderboard
     AtomGen benchmarks: AI-AtomGen-<probe>-<dataset>-test-rmse.csv.zip
     (structures) and AI-AtomGen-<probe>_<p>-<dataset>-test-mae.csv.zip for
     p = a, b, c, alpha, beta, gamma.

Examples
  # experiment one, Qwen3-4B, XRD with formula, space group and pattern
  python scripts/train_and_predict.py --config xrd-formula_signal_spg \\
      --model unsloth/Qwen3-4B-unsloth-bnb-4bit --out runs/qwen3_4b_xrd

  # the full JARVIS-DFT XRD benchmark (73,374 train / 8,152 test)
  python scripts/train_and_predict.py --config dft_3d_diffract \\
      --model unsloth/Qwen3-4B-unsloth-bnb-4bit --out runs/qwen3_4b_xrd_full

  # only step 4, from an existing prediction file
  python scripts/train_and_predict.py --config xrd-formula_signal_spg \\
      --out runs/qwen3_4b_xrd --leaderboard-only

Needs one GPU and `pip install -e .` from the repository root. The text
configurations are supported (experiment one, the text arm of experiment
two, dft_3d_diffract and dft_3d_edos); the image configurations of
experiment two use the vision trainer of AtomGPT instead.
"""
import argparse
import csv
import io
import json
import math
import os
import subprocess
import sys
import zipfile
from pathlib import Path

DATASET_REPO = "knc6/characterizationbench"
REPO = Path(__file__).resolve().parents[1]
BENCHMARK_GPU = REPO / "results" / "experiment_1" / "benchmark_gpu"

# Modality of a dataset configuration -> (probe, dataset) of its leaderboard
# benchmark. The experiment-one splits of XRD and eDOS are the 16k subsets
# (dft_3d_small); dft_3d_diffract and dft_3d_edos are the full splits.
LEADERBOARD = {
    "ir": ("ir", "dft_3d"),
    "raman": ("raman", "ramandb"),
    "ins": ("ins", "dft_3d"),
    "nqr": ("nqr", "dft_3d"),
    "uvvis": ("uvvis", "dft_3d"),
    "edos": ("edos", "dft_3d_small"),
    "xrd": ("diffract", "dft_3d_small"),
    "dft_3d_diffract": ("diffract", "dft_3d"),
    "dft_3d_edos": ("edos", "dft_3d"),
}
PARAMS = ["a", "b", "c", "alpha", "beta", "gamma"]


def modality_of(config_name):
    """xrd-formula_spg -> xrd, exp2-ir-text-formula -> ir."""
    if config_name in LEADERBOARD:
        return config_name
    parts = config_name.split("-")
    return parts[1] if parts[0] == "exp2" else parts[0]


def prepare_dataset(config_name, out, num_val, seed):
    """Download one configuration and save it as a DatasetDict on disk."""
    from datasets import DatasetDict, load_dataset

    ds = load_dataset(DATASET_REPO, config_name)
    if "image" in ds["train"].column_names:
        sys.exit(
            f"{config_name} is an image configuration; this script "
            "trains the text models only."
        )
    if "validation" not in ds:
        # The full benchmarks have train and test only: take the early
        # stopping records from the train split, as in the paper.
        split = ds["train"].train_test_split(test_size=num_val, seed=seed)
        ds = DatasetDict(
            train=split["train"], validation=split["test"], test=ds["test"]
        )
    path = out / "dataset"
    ds.save_to_disk(str(path))
    return path, ds


def model_settings(model):
    """Batch size and learning rate chosen for this model in the paper."""
    name = model.split("/")[-1]
    path = BENCHMARK_GPU / name / "settings.json"
    if path.exists():
        return json.loads(path.read_text())
    return {
        "per_device_train_batch_size": 4,
        "gradient_accumulation_steps": 1,
        "learning_rate": 2e-4,
        "gen_batch_size": 16,
    }


def write_config(args, dataset_path, ds, out):
    settings = model_settings(args.model)
    batch = settings["per_device_train_batch_size"]
    accum = settings["gradient_accumulation_steps"]
    steps_per_epoch = math.ceil(len(ds["train"]) / (batch * accum))
    instructions = set(ds["test"].unique("instruction"))
    config = {
        "alpaca_dataset_path": str(dataset_path),
        "id_prop_path": None,
        "prefix": f"{args.config}_{args.model.split('/')[-1]}",
        "model_name": args.model,
        "load_in_4bit": True,
        "num_train": len(ds["train"]),
        "num_val": len(ds["validation"]),
        "num_test": len(ds["test"]),
        "instruction": instructions.pop(),
        "val_ratio": 0.0,
        "num_epochs": args.epochs,
        "per_device_train_batch_size": batch,
        "gradient_accumulation_steps": accum,
        "learning_rate": settings["learning_rate"],
        "gen_batch_size": settings["gen_batch_size"],
        "warmup_steps": max(1, round(steps_per_epoch * 0.10)),
        "lora_rank": 16,
        "lora_alpha": 16,
        "optim": "adamw_8bit",
        "lr_scheduler_type": "linear",
        "seed_val": args.seed,
        "logging_steps": 10,
        "save_strategy": "epoch",
        "resume_from_checkpoint": True,
        "evaluation_strategy": "no",
        "callback_samples": 0,
        "dataset_num_proc": 2,
        "max_seq_length": 2048,
        "dtype": None,
        "alpaca_prompt": (
            "### Instruction:\n{}\n### Input:\n{}\n### Output:\n{}"
        ),
        "early_stopping": True,
        "early_stopping_strategy": "steps",
        "early_stopping_steps": max(1, round(steps_per_epoch / 2)),
        "early_stopping_patience": 4,
        "early_stopping_min_delta": 0.0,
        "early_stopping_num_val": 50,
        "early_stopping_min_valid_fraction": 0.5,
        "output_dir": str(out / "outputs"),
        "model_save_path": str(out / "lora_model"),
        "csv_out": "predictions.csv",
    }
    path = out / "config.json"
    path.write_text(json.dumps(config, indent=2))
    return path


def lattice_of_output(text):
    """'3.64 3.64 5.93\\n90 90 120\\n...' -> [a, b, c, alpha, beta, gamma]."""
    lines = text.strip().splitlines()
    return [float(x) for x in lines[0].split()[:3] + lines[1].split()[:3]]


def lattice_of_poscar(text):
    from jarvis.io.vasp.inputs import Poscar

    lat = Poscar.from_string(text.replace("\\n", "\n")).atoms.lattice
    return [float(x) for x in list(lat.abc) + list(lat.angles)]


def placeholder(mean_lattice):
    """One H atom in the mean training cell, for materials with no structure,
    as a POSCAR string with escaped newlines (the leaderboard format)."""
    from jarvis.core.atoms import Atoms
    from jarvis.core.lattice import Lattice
    from jarvis.io.vasp.inputs import Poscar

    lat = Lattice.from_parameters(*mean_lattice)
    atoms = Atoms(
        lattice_mat=lat.matrix,
        elements=["H"],
        coords=[[0, 0, 0]],
        cartesian=False,
    )
    return Poscar(atoms).to_string().replace("\n", "\\n")


def write_leaderboard(config_name, out, ds=None):
    from datasets import load_from_disk

    probe, dataset = LEADERBOARD.get(modality_of(config_name), (None, None))
    if probe is None:
        print(
            f"{config_name}: no leaderboard benchmark (the STEM split of "
            "the paper is its own); predictions.csv is the result."
        )
        return
    ds = ds or load_from_disk(str(out / "dataset"))
    truth = {r["id"]: lattice_of_output(r["output"]) for r in ds["test"]}
    train = [lattice_of_output(r["output"]) for r in ds["train"]]
    mean = [sum(col) / len(col) for col in zip(*train)]

    pred_file = next(out.rglob("predictions.csv"), None)
    if pred_file is None:
        sys.exit(f"No predictions.csv under {out}")
    preds = {}
    with open(pred_file) as f:
        for row in csv.DictReader(f):
            try:
                values = lattice_of_poscar(row["prediction"])
            except Exception:
                continue
            preds[row["id"]] = (values, row["prediction"])
    missing = [i for i in truth if i not in preds]
    print(
        f"{len(truth)} test materials, {len(missing)} without a parseable "
        "structure (submitted as one H atom in the mean training cell)"
    )

    rows = {p: [] for p in PARAMS}
    structures = []
    for mid, target in truth.items():
        if mid in preds:
            values, poscar = preds[mid]
        else:
            values, poscar = mean, placeholder(mean)
        for p, t, v in zip(PARAMS, target, values):
            rows[p].append((mid, t, round(v, 4)))
        structures.append((mid, "", poscar))

    def write_zip(name, table):
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["id", "target", "prediction"])
        w.writerows(table)
        with zipfile.ZipFile(
            out / f"{name}.zip", "w", zipfile.ZIP_DEFLATED
        ) as z:
            z.writestr(name, buf.getvalue())

    write_zip(f"AI-AtomGen-{probe}-{dataset}-test-rmse.csv", structures)
    for p in PARAMS:
        write_zip(f"AI-AtomGen-{probe}_{p}-{dataset}-test-mae.csv", rows[p])
    mae_a = sum(abs(t - v) for _, t, v in rows["a"]) / len(rows["a"])
    print(f"wrote 7 leaderboard files to {out}; MAE of a = {mae_a:.3f} A")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--config",
        required=True,
        help="configuration of knc6/characterizationbench, "
        "for example xrd-formula_signal_spg or dft_3d_diffract",
    )
    ap.add_argument(
        "--model",
        default="unsloth/Qwen3-4B-unsloth-bnb-4bit",
        help="base model on Hugging Face",
    )
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--epochs", type=int, default=50)
    ap.add_argument(
        "--num-val",
        type=int,
        default=50,
        help="validation records taken from train when the "
        "configuration has no validation split",
    )
    ap.add_argument("--seed", type=int, default=676767)
    ap.add_argument(
        "--leaderboard-only",
        action="store_true",
        help="only convert an existing predictions.csv",
    )
    args = ap.parse_args()

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if args.leaderboard_only:
        write_leaderboard(args.config, out)
        return

    dataset_path, ds = prepare_dataset(
        args.config, out, args.num_val, args.seed
    )
    config = write_config(args, dataset_path, ds, out)
    print(
        f"training {args.model} on {args.config}: {len(ds['train'])} "
        f"train / {len(ds['validation'])} val / {len(ds['test'])} test"
    )
    subprocess.run(
        ["atomgpt_inverse_train", "--config_name", str(config)],
        cwd=out,
        check=True,
        env=dict(os.environ),
    )
    write_leaderboard(args.config, out, ds)


if __name__ == "__main__":
    main()
