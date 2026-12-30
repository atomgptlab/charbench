#!/bin/bash
#SBATCH --job-name=cb_experiment_1_alpaca
#SBATCH --partition=gpu
#SBATCH --exclude=atomgptlab03
#SBATCH --cpus-per-task=2
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH --output=/data/ccamp104/repositories/charbench/datasets/experiment_1/%x_%j.out
# Makes the alpaca datasets of Experiment 1, then compares them with the earlier datasets.
# Anything after the file name is passed on to make_alpaca_datasets.py, for example:
#   sbatch make_alpaca_datasets.sbatch xrd --force
#
# The GPU nodes are ARM machines, so the x86 conda env `atomgpt` cannot run there.
# This uses the ARM env instead, by the path of its Python. No GPU is requested,
# and CUDA_VISIBLE_DEVICES is emptied so nothing touches one.
set -eo pipefail
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export CUDA_VISIBLE_DEVICES=
export HF_DATASETS_DISABLE_PROGRESS_BARS=1 TQDM_DISABLE=1
cd /data/ccamp104/repositories/charbench/datasets/experiment_1
/data/ccamp104/envs/atomgpt-arm/bin/python make_alpaca_datasets.py "$@"
/data/ccamp104/envs/atomgpt-arm/bin/python check_against_old_text.py
