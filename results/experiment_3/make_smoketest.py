#!/usr/bin/env python3
"""Make a small smoketest of Experiment 3: every model and arm on a few records.

The real runs train for hours. Each smoketest run does the same things in minutes
(load the model, train, check early stopping, generate the test structures), so that
errors show up before the 60 real jobs are submitted.

    conda activate atomgpt                       # needs `datasets`
    python make_smoketest.py                      # write the small datasets and the run files
    for f in smoketest/*/*/*/*/train.sbatch; do sbatch "$f"; done
    sbatch score_experiment_3.sbatch --smoketest  # when the jobs have ended

There are 18 runs: 3 pairs x 3 arms x 2 modalities, all with the configuration
formula_signal_spg (the longest prompt). Each uses the first 96 training, 4 validation
and 8 test records of the real dataset, and trains for 2 epochs (96 steps) with an
early-stopping check every 24 steps. That is long enough for a working run to write
some valid structures; a run whose test structures are all invalid has not passed.
Everything else is as in make_train_files.py.

Files go to results/experiment_3/smoketest/ and datasets/experiment_3/smoketest/, with
job names starting cb3smoke_, apart from the real runs.
"""
import json
import sys
from pathlib import Path

from datasets import DatasetDict, load_from_disk

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from make_train_files import ATOMBENCH, ATOMGPT, ENV, HF_HOME, SBATCH, dataset_info, make_config  # noqa: E402
from runs import DATASETS, all_runs  # noqa: E402

CONFIGURATION = "formula_signal_spg"
SIZES = {"train": 96, "validation": 4, "test": 8}
TIME = "01:00:00"


def main():
    for run in all_runs():
        if run["configuration"] != CONFIGURATION:
            continue

        # The small dataset: the first records of each split of the real one.
        folder = Path(run["modality"]) / run["representation"] / CONFIGURATION
        small_dataset = DATASETS / "smoketest" / folder
        if not (small_dataset / "dataset_dict.json").exists():
            dataset = load_from_disk(str(run["dataset"]))
            small = DatasetDict({split: dataset[split].select(range(n)) for split, n in SIZES.items()})
            small.save_to_disk(str(small_dataset))
            print("wrote", small_dataset)

        # The run directory, with the settings of the real run except for its length.
        leaf = HERE / "smoketest" / run["pair"] / run["arm"] / run["modality"] / CONFIGURATION
        job_name = f"cb3smoke_{run['pair']}_{run['arm']}_{run['modality']}"
        run = {**run, "dataset": small_dataset, "leaf": leaf}
        info = dataset_info(small_dataset)
        config = make_config(run, info)
        config.update({"num_epochs": 2, "early_stopping_num_val": SIZES["validation"], "logging_steps": 1})
        if "prefix" in config:
            config["prefix"] = job_name
        sbatch = SBATCH.format(
            job_name=job_name, time=TIME, leaf=leaf, arm=run["arm"], model=run["model"],
            modality=run["modality"], configuration=CONFIGURATION, dataset=small_dataset,
            num_train=info["num_train"], num_val=info["num_val"], num_test=info["num_test"],
            hf_home=HF_HOME, atomgpt=ATOMGPT, atombench=ATOMBENCH, env=ENV,
            trainer="inverse_models" if run["representation"] == "text" else "inverse_vision",
        )
        (leaf / "run").mkdir(parents=True, exist_ok=True)
        (leaf / "config.json").write_text(json.dumps(config, indent=4) + "\n")
        (leaf / "train.sbatch").write_text(sbatch)
        print("wrote", leaf)


if __name__ == "__main__":
    main()
