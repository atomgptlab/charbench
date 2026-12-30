#!/bin/bash
# Experiment 1: build eDOS data, regenerate all datasets and configs, submit jobs.
# Run from charbench repo root with `conda activate atomgpt`.
set -euo pipefail
cd /data/ccamp104/repositories/charbench

# 1. Build the eDOS crystal-pattern pair file (~55,659 records from JARVIS edos_pdos)
python datasets/crystal_pattern_pairs/make_crystal_pattern_pairs.py edos

# 2. Regenerate all 28 alpaca datasets (7 modalities x 4 configs)
#    Runs on a GPU node (ARM env has spglib); --wait blocks until done.
sbatch --wait datasets/experiment_1/make_alpaca_datasets.sbatch --force

# 3. Create eDOS result directories (11 models x 4 configs x edos = 44 new dirs)
python results/experiment_1/make_model_dirs.py

# 4. Write config.json and train.sbatch into all 308 directories
python results/experiment_1/make_train_files.py --force

# 5. Submit all 308 training jobs
python results/experiment_1/submit_train_jobs.py
