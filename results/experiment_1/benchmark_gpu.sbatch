#!/bin/bash
#SBATCH --job-name=cb_benchmark_gpu
#SBATCH --partition=gpu
#SBATCH --gres=gpu:1
#SBATCH --array=0-10
#SBATCH --time=12:00:00
#SBATCH --output=/path/to/charbench/results/experiment_1/benchmark_gpu/%x_%A_%a.out
# Experiment 1: find the fastest training and generation batch sizes for each
# model on this cluster's GPUs. One job per model; the array number is the
# model's position in MODELS (make_model_dirs.py). No --mem, like the training
# jobs, so the benchmark meets the same memory conditions as they do.
#
#   mkdir -p benchmark_gpu               # the folder for the logs must exist
#   sbatch benchmark_gpu.sbatch          # all 11 models
#   sbatch --array=3 benchmark_gpu.sbatch   # one model again (finished measurements are kept)
set -eo pipefail
export HF_HOME=/path/to/hf_cache
export HF_HUB_DISABLE_PROGRESS_BARS=1 TQDM_DISABLE=1
export PYTHONPATH=/path/to/charbench/atomgpt:/path/to/charbench/atombench${PYTHONPATH:+:$PYTHONPATH}
cd /path/to/charbench/results/experiment_1
/path/to/envs/atomgpt-arm/bin/python -u benchmark_gpu.py --model "$SLURM_ARRAY_TASK_ID"
