#!/usr/bin/env python3
"""Write the files of the sampling runs behind the figure of the EXP3 error histograms.

The figure compares, for one STEM material and one XRD material, the errors of
many sampled crystal structures from two trained instances of Qwen3-VL-8B:

    without_image   the instance fine-tuned with the stoichiometry alone
                    (results/experiment_3/qwen/vlm_text/<modality>/formula)
    with_image      the instance fine-tuned with the stoichiometry and the image
                    (results/experiment_3/qwen/vlm_image/<modality>/formula_signal)

Both instances were trained in EXP2 of the manuscript (results/experiment_3).
Neither prompt contains the space group.

One run = one modality and one of the two instances. A run samples structures
for every material listed below for its modality, until 100 sampled texts
parse as a crystal structure, and never more than 200 texts per material.
More materials than the figure needs are sampled, so that the two materials
of the figure can be chosen afterwards.

    python3 make_job_files.py        # writes <modality>/<run>/ids.txt and sample.sbatch
    sbatch <modality>/<run>/sample.sbatch

Only the standard library is needed. Safe to run again.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
TRAINED = REPO / "results" / "experiment_3" / "qwen"
ATOMGPT = Path("/data/ccamp104/repositories/atomgpt-experiment-3")
PYTHON = "/data/ccamp104/envs/atomgpt-arm-exp3/bin/python"

# Test materials of datasets/experiment_3, chosen because they are well known.
MATERIALS = {
    "stem": [
        "MgCl2-85b63b2e4472_1x1x1_001",
        "PtS2-b4af6c0363a1_1x1x1_001",
        "MoSSe-de7ac5fc6945_1x1x1_001",
    ],
    "xrd": [
        "JVASP-19679",  # ZrN, rock salt
        "JVASP-1008",   # Sn, diamond cubic
        "JVASP-34498",  # BaF2, orthorhombic high-pressure form
    ],
}

# Run name -> directory of the finished training run, below results/experiment_3/qwen.
RUNS = {
    "without_image": "vlm_text/{modality}/formula",
    "with_image": "vlm_image/{modality}/formula_signal",
}

SEED = 676767
NUM_PARSED = 100    # sample until this many texts parse as a crystal ...
MAX_OUTPUTS = 200   # ... but never more than this many texts per material

JOB_FILE = """#!/bin/bash
#SBATCH --job-name=cb2img_{modality}_{run}
#SBATCH --partition=gpu
#SBATCH --gres=gpu:1
#SBATCH --exclude=atomgptlab03,atomgptlab08
#SBATCH --time=12:00:00
#SBATCH --output={dir}/%x_%j.out
# Sample crystal structures for {n_materials} test materials of {modality} from the
# Qwen3-VL-8B instance trained in {training_dir}.
# Per material: sample until {num_parsed} texts parse, at most {max_outputs} texts.
# If the job is interrupted, submit it again: it carries on where it stopped.
set -euo pipefail
export HF_HOME=/data/ccamp104/hf_cache HF_HUB_DISABLE_PROGRESS_BARS=1 TQDM_DISABLE=1
export PYTHONPATH={atomgpt}:{repo}/atombench${{PYTHONPATH:+:$PYTHONPATH}}
cd {dir}
{python} -m atomgpt.inverse_models.sample_structures \\
    --config_name {training_dir}/config.json \\
    --ids_file {dir}/ids.txt \\
    --output_dir {dir}/samples \\
    --num_parsed {num_parsed} --max_outputs {max_outputs} --seed {seed}
"""


def main():
    for modality, ids in MATERIALS.items():
        for run, training in RUNS.items():
            training_dir = TRAINED / training.format(modality=modality)
            weights = training_dir / "run" / "lora_model" / "adapter_model.safetensors"
            if not weights.exists():
                raise SystemExit(f"No trained weights: {weights}")
            run_dir = HERE / modality / run
            run_dir.mkdir(parents=True, exist_ok=True)
            (run_dir / "ids.txt").write_text("\n".join(ids) + "\n")
            (run_dir / "sample.sbatch").write_text(JOB_FILE.format(
                modality=modality, run=run, dir=run_dir, training_dir=training_dir,
                n_materials=len(ids), num_parsed=NUM_PARSED, max_outputs=MAX_OUTPUTS,
                seed=SEED, atomgpt=ATOMGPT, repo=REPO, python=PYTHON))
            print("Wrote", run_dir)


if __name__ == "__main__":
    main()
