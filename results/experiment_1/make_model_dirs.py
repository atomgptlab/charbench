#!/usr/bin/env python3
"""Create the results directory tree for Experiment 1.

Creates results/experiment_1/<model_class>/<model_name>/<configuration>/<modality>/
for every combination of model, information configuration and modality.

    python make_model_dirs.py              # create the directories
    python make_model_dirs.py --dry-run    # only report what would be created
"""
import argparse
from pathlib import Path

HERE = Path(__file__).resolve().parent

MODELS = [
    # (model_class, model_name, repo_id, param_billions, trust_remote_code)
    ("qwen3", "Qwen3-0.6B-unsloth-bnb-4bit", "unsloth/Qwen3-0.6B-unsloth-bnb-4bit", 0.6, False),
    ("qwen3", "Qwen3-1.7B-unsloth-bnb-4bit", "unsloth/Qwen3-1.7B-unsloth-bnb-4bit", 1.7, False),
    ("qwen3", "Qwen3-4B-unsloth-bnb-4bit", "unsloth/Qwen3-4B-unsloth-bnb-4bit", 4.0, False),
    ("qwen3", "Qwen3-8B-unsloth-bnb-4bit", "unsloth/Qwen3-8B-unsloth-bnb-4bit", 8.0, False),
    ("qwen3", "Qwen3-14B-unsloth-bnb-4bit", "unsloth/Qwen3-14B-unsloth-bnb-4bit", 14.0, False),
    ("gemma-3", "gemma-3-270m-it-unsloth-bnb-4bit", "unsloth/gemma-3-270m-it-unsloth-bnb-4bit", 0.27, False),
    ("gemma-3", "gemma-3-1b-it-unsloth-bnb-4bit", "unsloth/gemma-3-1b-it-unsloth-bnb-4bit", 1.0, False),
    ("gemma-3", "gemma-3-4b-it-unsloth-bnb-4bit", "unsloth/gemma-3-4b-it-unsloth-bnb-4bit", 4.3, False),
    ("gemma-3", "gemma-3-12b-it-unsloth-bnb-4bit", "unsloth/gemma-3-12b-it-unsloth-bnb-4bit", 12.19, False),
    ("gemma-3", "gemma-3-27b-it-unsloth-bnb-4bit", "unsloth/gemma-3-27b-it-unsloth-bnb-4bit", 27.43, False),
    ("glm-4", "GLM-4-32B-0414-unsloth-bnb-4bit", "unsloth/GLM-4-32B-0414-unsloth-bnb-4bit", 32.6, False),
]

CONFIGURATIONS = ["formula", "formula_spg", "formula_signal", "formula_signal_spg"]
MODALITIES = ["ir", "raman", "ins", "uvvis", "nqr", "xrd", "edos"]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    created = 0
    total = 0
    for model_class, model_name, _, _, _ in MODELS:
        for config in CONFIGURATIONS:
            for modality in MODALITIES:
                total += 1
                path = HERE / model_class / model_name / config / modality
                if not path.exists():
                    created += 1
                    if not args.dry_run:
                        path.mkdir(parents=True)

    verb = "Would create" if args.dry_run else "Created"
    print(f"{len(MODELS)} models x {len(CONFIGURATIONS)} configurations x "
          f"{len(MODALITIES)} modalities = {total} directories")
    print(f"{verb} {created}; {total - created} already existed")


if __name__ == "__main__":
    main()
