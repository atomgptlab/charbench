#!/usr/bin/env python3
"""Write the directory, the list of materials and the Slurm job file of every Experiment 2 run.

    python make_job_files.py                 # the 56 runs
    python make_job_files.py --reduced-set   # the quick check: 5 runs, 3 materials each

Needs materials.json (python choose_materials.py). Safe to run again.
"""
import argparse
import json

from runs import (ATOMGPT, HERE, MAX_OUTPUTS, NUM_PARSED, REDUCED_SET_MATERIALS,
                  REPO, SEED, all_runs)

JOB_FILE = """#!/bin/bash
#SBATCH --job-name={job_name}
#SBATCH --partition=gpu
#SBATCH --gres=gpu:1
#SBATCH --exclude=atomgptlab03,atomgptlab05
#SBATCH --time=12:00:00
#SBATCH --output={dir}/%x_%j.out
# Experiment 2: sample crystal structures for {n_materials} test materials of
# {modality}/{configuration} from the {model_name} model trained in Experiment 1.
# Per material: sample until {num_parsed} texts parse, at most {max_outputs} texts.
# If the job is interrupted, submit it again: it carries on where it stopped.
set -euo pipefail
export HF_HOME=/data/ccamp104/hf_cache HF_HUB_DISABLE_PROGRESS_BARS=1 TQDM_DISABLE=1
export PYTHONPATH={atomgpt}:{repo}/atombench${{PYTHONPATH:+:$PYTHONPATH}}
cd {dir}
/data/ccamp104/envs/atomgpt-arm/bin/python -m atomgpt.inverse_models.sample_structures \\
    --config_name {training_config} \\
    --ids_file {dir}/ids.txt \\
    --output_dir {dir}/samples \\
    --num_parsed {num_parsed} --max_outputs {max_outputs} --seed {seed}
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--reduced-set", action="store_true")
    args = ap.parse_args()

    materials = json.loads((HERE / "materials.json").read_text())
    runs = all_runs(reduced_set=args.reduced_set)
    not_trained = 0
    for run in runs:
        ids = materials[run["modality"]]
        if args.reduced_set:
            ids = ids[:REDUCED_SET_MATERIALS]
        run["dir"].mkdir(parents=True, exist_ok=True)
        (run["dir"] / "ids.txt").write_text("\n".join(ids) + "\n")
        (run["dir"] / "sample.sbatch").write_text(JOB_FILE.format(
            n_materials=len(ids), num_parsed=NUM_PARSED, max_outputs=MAX_OUTPUTS,
            seed=SEED, atomgpt=ATOMGPT, repo=REPO, **run))
        if not run["trained_weights"].exists():
            not_trained += 1
            print("No trained weights yet:", run["training_dir"])
    print(f"Wrote {len(runs)} run directories under {runs[0]['dir'].parents[3]}")
    print(f"{not_trained} of them wait for an Experiment 1 training run to finish")


if __name__ == "__main__":
    main()
