#!/bin/bash
#SBATCH --job-name=cb2img_stem_with_image
#SBATCH --partition=gpu
#SBATCH --gres=gpu:1
#SBATCH --exclude=atomgptlab03,atomgptlab08
#SBATCH --time=12:00:00
#SBATCH --output=/path/to/charbench/results/experiment_2_images/stem/with_image/%x_%j.out
# Sample crystal structures for 3 test materials of stem from the
# Qwen3-VL-8B instance trained in /path/to/charbench/results/experiment_3/qwen/vlm_image/stem/formula_signal.
# Per material: sample until 100 texts parse, at most 200 texts.
# If the job is interrupted, submit it again: it carries on where it stopped.
set -euo pipefail
export HF_HOME=/path/to/hf_cache HF_HUB_DISABLE_PROGRESS_BARS=1 TQDM_DISABLE=1
export PYTHONPATH=/path/to/atomgpt-experiment-3:/path/to/charbench/atombench${PYTHONPATH:+:$PYTHONPATH}
cd /path/to/charbench/results/experiment_2_images/stem/with_image
/path/to/envs/atomgpt-arm-exp3/bin/python -m atomgpt.inverse_models.sample_structures \
    --config_name /path/to/charbench/results/experiment_3/qwen/vlm_image/stem/formula_signal/config.json \
    --ids_file /path/to/charbench/results/experiment_2_images/stem/with_image/ids.txt \
    --output_dir /path/to/charbench/results/experiment_2_images/stem/with_image/samples \
    --num_parsed 100 --max_outputs 200 --seed 676767
