#!/bin/bash
#SBATCH --job-name=cb2_score
#SBATCH --partition=gpu
#SBATCH --cpus-per-task=12
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH --output=/data/ccamp104/repositories/charbench/results/experiment_2/%x_%j.out
# Computes the AMD error of every sampled crystal of Experiment 2 (CPU only).
# It runs on a GPU-partition node because the env with pymatgen +
# average-minimum-distance (csp-score) is aarch64. No GPU is requested.
#   sbatch score_samples.sbatch                 the 56 runs
#   sbatch score_samples.sbatch --reduced-set   the quick check
set -euo pipefail
export CUDA_VISIBLE_DEVICES=
cd /data/ccamp104/repositories/charbench/results/experiment_2
/data/ccamp104/envs/csp-score/bin/python score_samples.py "$@"
