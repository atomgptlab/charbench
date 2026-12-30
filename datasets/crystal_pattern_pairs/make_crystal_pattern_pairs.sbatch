#!/bin/bash
#SBATCH --job-name=cb_crystal_pattern_pairs
#SBATCH --partition=gpu
#SBATCH --exclude=atomgptlab03
#SBATCH --cpus-per-task=16
#SBATCH --mem=64G
#SBATCH --time=24:00:00
#SBATCH --output=/data/ccamp104/repositories/charbench/datasets/crystal_pattern_pairs/%x_%j.out
# Builds the seven crystal-pattern pair datasets. Anything after the file name is
# passed on to the Python script, for example:  sbatch make_crystal_pattern_pairs.sbatch xrd
# The XRD simulation uses all the CPUs of the job, one structure per CPU, so every
# process is held to one thread.
#
# The GPU nodes are ARM machines, so the x86 conda env `atomgpt` cannot run there.
# This uses the ARM env instead, by the path of its Python. No GPU is requested,
# and CUDA_VISIBLE_DEVICES is emptied so nothing touches one.
set -eo pipefail
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export CUDA_VISIBLE_DEVICES=
export HF_HUB_DISABLE_PROGRESS_BARS=1 TQDM_DISABLE=1
cd /data/ccamp104/repositories/charbench/datasets/crystal_pattern_pairs
/data/ccamp104/envs/atomgpt-arm/bin/python make_crystal_pattern_pairs.py "$@"
