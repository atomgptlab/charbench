#!/bin/bash
#SBATCH --job-name=cb_score_runs
#SBATCH --partition=gpu
#SBATCH --exclude=atomgptlab03
#SBATCH --cpus-per-task=12
#SBATCH --time=01:00:00
#SBATCH --mem=32G
#SBATCH --output=/data/ccamp104/repositories/charbench/results/compiled_runs/%x_%j.out
# Scores every run in manifest.json (CPU only). It runs on a GPU-partition node
# because the env with pymatgen + average-minimum-distance (csp-score) is aarch64.
# No GPU is requested, and CUDA_VISIBLE_DEVICES is emptied so nothing touches one.
set -euo pipefail
export CUDA_VISIBLE_DEVICES=
cd /data/ccamp104/repositories/charbench/results/compiled_runs
/data/ccamp104/envs/csp-score/bin/python score_runs.py
