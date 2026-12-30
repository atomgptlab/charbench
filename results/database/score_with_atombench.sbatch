#!/bin/bash
#SBATCH --job-name=cb_score_with_atombench
#SBATCH --partition=gpu
#SBATCH --nodelist=atomgptlab03
#SBATCH --cpus-per-task=20
#SBATCH --mem=64G
#SBATCH --time=2-00:00:00
#SBATCH --requeue
#SBATCH --open-mode=append
#SBATCH --output=/data/ccamp104/repositories/charbench/results/database/%x_%j.out
# Scores every run of experiment_1 and experiment_3 with the full AtomBench metric suite
# (CPU only, no GPU is requested), then rebuilds the SQLite database and checks it.
# Anything after the file name is the list of experiments, for example:
#   sbatch score_with_atombench.sbatch experiment_3
#
# Safe to stop and start again: the result of every finished run is saved in its run
# directory, so a new start continues with the first run that is not scored. Slurm
# puts the job back in the queue by itself if the node fails (--requeue). If the job
# ends for another reason, submit this file again.
#
# The environment with atombench (csp-score) is aarch64, which is why this runs on a
# GPU-partition node.
set -uo pipefail
export CUDA_VISIBLE_DEVICES=
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
cd /data/ccamp104/repositories/charbench/results/database
PYTHON=/data/ccamp104/envs/csp-score/bin/python
# The csp-score environment has an older AtomBench installed from /data/ccamp104/atombench.
# This puts the atombench submodule of this repository in front of it.
export PYTHONPATH=/data/ccamp104/repositories/charbench/atombench

echo "started $(date) on $(hostname)"
$PYTHON -W ignore score_with_atombench.py --jobs "$SLURM_CPUS_PER_TASK" "$@"
scoring_exit=$?
echo "scoring ended $(date) with exit code $scoring_exit"

# Rebuild the database from the score files, also when some runs failed, so that
# everything scored so far is in it. The old file is removed because the tables changed.
rm -f results.sqlite
$PYTHON port_scores.py
$PYTHON check_database.py
exit $scoring_exit
