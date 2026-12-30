#!/bin/bash
#SBATCH --job-name=cb_verify_models
#SBATCH --partition=gpu
#SBATCH --gres=gpu:1
#SBATCH --exclude=atomgptlab03
#SBATCH --mem=96G
#SBATCH --time=04:00:00
#SBATCH --output=/path/to/charbench/results/experiment_1/%x_%j.out
# Verify that every non-Qwen3 model in Experiment 1 can load, accept LoRA,
# and do a forward pass + generation. Models are loaded one at a time.
set -eo pipefail
export HF_HOME=/path/to/hf_cache
export HF_HUB_DISABLE_PROGRESS_BARS=1 TQDM_DISABLE=1
export PYTHONPATH=/path/to/charbench/atomgpt${PYTHONPATH:+:$PYTHONPATH}
cd /path/to/charbench/results/experiment_1
/path/to/envs/atomgpt-arm/bin/python verify_models.py
