#!/bin/bash
# Make datasets/experiment_1/stem/<configuration> for Experiment 1.
#
# Experiment 1 trains on textual STEM with the datasets of Experiment 3, unchanged.
# This script copies datasets/experiment_3/stem/text/<configuration> (made by
# datasets/experiment_3/make_datasets.py) to datasets/experiment_1/stem/<configuration>,
# and materials.json (the ids in each split) next to them.
#
# It then checks that every copied file is byte for byte the file of Experiment 3,
# and writes the sha256 sum of every file to datasets/experiment_1/stem/sha256.txt.
# On another cluster, check a copy of the folder with:
#     cd datasets/experiment_1/stem && sha256sum -c sha256.txt
#
#     bash copy_stem_from_experiment_3.sh
set -euo pipefail
cd "$(dirname "$0")"

SOURCE=../experiment_3/stem
CONFIGURATIONS="formula formula_spg formula_signal formula_signal_spg"

if [ -e stem ]; then
    echo "datasets/experiment_1/stem exists already; remove it to copy again" >&2
    exit 1
fi

mkdir stem
for configuration in $CONFIGURATIONS; do
    cp -r "$SOURCE/text/$configuration" "stem/$configuration"
done
cp "$SOURCE/materials.json" stem/materials.json

# The sums are taken from the files of Experiment 3 and checked against the copies.
(cd "$SOURCE/text" && find $CONFIGURATIONS -type f | sort | xargs sha256sum) > stem/sha256.txt
(cd "$SOURCE" && sha256sum materials.json) >> stem/sha256.txt
(cd stem && sha256sum -c --quiet sha256.txt)
echo "copied and checked $(wc -l < stem/sha256.txt) files; sums are in datasets/experiment_1/stem/sha256.txt"
