#!/bin/bash
#SBATCH --job-name=cb_experiment_3_datasets
#SBATCH --partition=gpu
#SBATCH --cpus-per-task=2
#SBATCH --mem=48G
#SBATCH --time=06:00:00
#SBATCH --output=/data/ccamp104/repositories/charbench/datasets/experiment_3/%x_%j.out
# Makes the datasets of Experiment 3. Anything after the file name is passed on to
# make_datasets.py, for example:
#   sbatch make_datasets.sbatch stem --force
#
# The GPU nodes are ARM machines, so this uses the ARM env by the path of its Python.
# No GPU is requested, and CUDA_VISIBLE_DEVICES is emptied so nothing touches one.
set -eo pipefail
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export CUDA_VISIBLE_DEVICES=
export HF_DATASETS_DISABLE_PROGRESS_BARS=1 TQDM_DISABLE=1
cd /data/ccamp104/repositories/charbench/datasets/experiment_3
/data/ccamp104/envs/atomgpt-arm/bin/python make_datasets.py "$@"
