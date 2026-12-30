#!/bin/bash
#SBATCH --job-name=cb_experiment_3_score
#SBATCH --partition=gpu
#SBATCH --cpus-per-task=12
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH --output=/data/ccamp104/repositories/charbench/results/experiment_3/%x_%j.out
# Scores every Experiment 3 run (CPU only) and writes results.json. It runs on a
# GPU-partition node because the env with pymatgen + average-minimum-distance
# (csp-score) is aarch64. No GPU is requested.
set -euo pipefail
export CUDA_VISIBLE_DEVICES=
cd /data/ccamp104/repositories/charbench/results/experiment_3
/data/ccamp104/envs/csp-score/bin/python score_experiment_3.py "$@"
