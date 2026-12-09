#!/bin/bash
#SBATCH --job-name=cb_experiment_3_env
#SBATCH --partition=gpu
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=04:00:00
#SBATCH --output=/data/ccamp104/repositories/charbench/results/experiment_3/%x_%j.out
# Builds the environment of Experiment 3 and downloads its six models.
#
# Qwen3-VL needs transformers 4.57 or newer; the Experiment 1 environment
# (atomgpt-arm) has 4.51.3. Instead of changing that environment under the running
# Experiment 1 jobs, this makes a small virtual environment on top of it: it sees
# every package of atomgpt-arm, and only the packages installed here (transformers
# and what it needs) replace theirs. atomgpt-arm itself is not touched.
# Runs on an ARM node, since atomgpt-arm is aarch64. No GPU is requested.
set -euo pipefail
export CUDA_VISIBLE_DEVICES=
BASE=/data/ccamp104/envs/atomgpt-arm
ENV=/data/ccamp104/envs/atomgpt-arm-exp3
export HF_HOME=/data/ccamp104/hf_cache HF_HUB_DISABLE_PROGRESS_BARS=1

if [ ! -x "$ENV/bin/python" ]; then
  "$BASE/bin/python" -m venv --system-site-packages "$ENV"
fi
"$ENV/bin/python" -m pip install "transformers==4.57.1"
# The processor of Qwen3-VL needs torchvision, which atomgpt-arm does not have. Naming the
# installed torch version makes pip pick the torchvision built for it and leave torch alone.
TORCH=$("$ENV/bin/python" -c "import torch; print(torch.__version__)")
"$ENV/bin/python" -m pip install --index-url https://download.pytorch.org/whl/cu130 torchvision "torch==$TORCH"

echo "--- versions ---"
"$ENV/bin/python" - <<'PY'
import importlib
# unsloth_zoo is not listed: it refuses to be imported on its own (AtomGPT loads it its own way).
for name in ["torch", "torchvision", "transformers", "trl", "peft", "datasets", "bitsandbytes"]:
    module = importlib.import_module(name)
    print(name, getattr(module, "__version__", "?"), module.__file__)
from transformers import Qwen3VLForConditionalGeneration  # noqa: F401
print("Qwen3-VL is available")
PY

echo "--- models ---"
"$ENV/bin/python" - <<'PY'
from huggingface_hub import snapshot_download
for repo in [
    "unsloth/Qwen3-8B-unsloth-bnb-4bit",
    "unsloth/Qwen3-VL-8B-Instruct-unsloth-bnb-4bit",
    "unsloth/Meta-Llama-3.1-8B-Instruct-bnb-4bit",
    "unsloth/Llama-3.2-11B-Vision-Instruct-unsloth-bnb-4bit",
    "unsloth/Mistral-Nemo-Instruct-2407-bnb-4bit",
    "unsloth/Pixtral-12B-2409-bnb-4bit",
]:
    print(repo, snapshot_download(repo), flush=True)
PY

echo "--- processors of the vision models ---"
"$ENV/bin/python" - <<'PY'
# Loading a processor fails here, not in 60 training jobs, when a package it needs is missing.
from transformers import AutoProcessor
for repo in [
    "unsloth/Qwen3-VL-8B-Instruct-unsloth-bnb-4bit",
    "unsloth/Llama-3.2-11B-Vision-Instruct-unsloth-bnb-4bit",
    "unsloth/Pixtral-12B-2409-bnb-4bit",
]:
    print(repo, type(AutoProcessor.from_pretrained(repo)).__name__, flush=True)
PY
