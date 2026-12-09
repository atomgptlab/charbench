#!/bin/bash
# Experiment 3 from start to finish. Run on the login node:
#   bash results/experiment_3/run_experiment_3.sh
# It prints each step as it starts, and stops at the first step that fails.
# Each step can also be run by hand.
set -euo pipefail
source /home/ccamp104/conda/miniconda3/etc/profile.d/conda.sh
conda activate atomgpt
cd /data/ccamp104/repositories/charbench

step="start"
announce() {
  step="$1"
  echo
  echo "==> $(date '+%Y-%m-%d %H:%M:%S')  $step"
}
trap 'echo; echo "!!! FAILED during: $step"; echo "    Nothing after this step was run."' ERR

# 1. The environment (Experiment 1's plus transformers 4.57.1, for Qwen3-VL) with the six
#    models, and the datasets (eight modalities, text and image). The two jobs run side
#    by side; --wait makes each sbatch return only when its job is done.
#sbatch --wait results/experiment_3/build_env.sbatch &
#build_env=$!
#sbatch --wait datasets/experiment_3/make_datasets.sbatch &
#make_datasets=$!
#wait "$build_env"
#wait "$make_datasets"

# Check that step 1 has been done, so no jobs are submitted into a broken setup.
announce "Checking the environment, the models and the datasets"
missing=0
if [ -x /data/ccamp104/envs/atomgpt-arm-exp3/bin/python ]; then
  echo "    ok       environment /data/ccamp104/envs/atomgpt-arm-exp3"
else
  echo "    MISSING  environment /data/ccamp104/envs/atomgpt-arm-exp3"; missing=1
fi
for model in Qwen3-8B-unsloth-bnb-4bit Qwen3-VL-8B-Instruct-unsloth-bnb-4bit \
             Meta-Llama-3.1-8B-Instruct-bnb-4bit Llama-3.2-11B-Vision-Instruct-unsloth-bnb-4bit \
             Mistral-Nemo-Instruct-2407-bnb-4bit Pixtral-12B-2409-bnb-4bit; do
  if [ -d "/data/ccamp104/hf_cache/hub/models--unsloth--$model/snapshots" ]; then
    echo "    ok       model unsloth/$model"
  else
    echo "    MISSING  model unsloth/$model"; missing=1
  fi
done
for dataset in datasets/experiment_3/{xrd,stem,ir,raman,ins,uvvis,edos,nqr}/text/{formula,formula_spg,formula_signal,formula_signal_spg} \
               datasets/experiment_3/{xrd,stem,ir,raman,ins,uvvis,edos,nqr}/image/{formula_signal,formula_signal_spg}; do
  if [ -f "$dataset/dataset_dict.json" ]; then
    echo "    ok       $dataset"
  else
    echo "    MISSING  $dataset"; missing=1
  fi
done
if [ "$missing" -ne 0 ]; then
  echo
  echo "Something from step 1 is missing. Run the job that makes it and wait for it to finish:"
  echo "    sbatch results/experiment_3/build_env.sbatch       (environment and models)"
  echo "    sbatch datasets/experiment_3/make_datasets.sbatch  (datasets)"
  echo "Then run this script again."
  exit 1
fi

# 2. The 240 run directories with config.json and train.sbatch.
announce "Step 2 of 4: writing the run directories (make_train_files.py)"
python results/experiment_3/make_train_files.py

# 3. Submit the 240 training jobs (safe to run again; skips queued and finished runs).
announce "Step 3 of 4: submitting the training jobs (submit_train_jobs.py)"
python results/experiment_3/submit_train_jobs.py

# 4. Score the runs into results/experiment_3/results.json. The scoring job waits in the
#    queue until every Experiment 3 training job (job names cb3_...) has ended.
announce "Step 4 of 4: submitting the scoring job"
training_jobs=$(squeue --me -h -o "%i %j" | awk '$2 ~ /^cb3_/ {print $1}' | paste -sd: -)
if [ -n "$training_jobs" ]; then
  n_jobs=$(echo "$training_jobs" | tr ':' '\n' | wc -l)
  scoring_job=$(sbatch --parsable --dependency=afterany:"$training_jobs" results/experiment_3/score_experiment_3.sbatch)
  echo "    scoring job $scoring_job will start after the $n_jobs queued training jobs end"
else
  scoring_job=$(sbatch --parsable results/experiment_3/score_experiment_3.sbatch)
  echo "    no training jobs are queued, so scoring job $scoring_job starts now"
fi

announce "Done"
echo "    Your Experiment 3 jobs in the queue:"
squeue --me -h -o "%j %T" | awk '$1 ~ /^(cb3_|cb_experiment_3)/ {print $2}' | sort | uniq -c | sed 's/^/      /'
echo "    Results will be written to results/experiment_3/results.json"
echo "    Scoring log: results/experiment_3/cb_experiment_3_score_${scoring_job}.out"
