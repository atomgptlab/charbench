"""Port the AtomBench scores of the run directories into results/database/results.sqlite.

    python3 port_scores.py                        # every experiment below
    python3 port_scores.py experiment_1           # only these
    python3 port_scores.py experiment_3 retrieval_baseline

This script does not score anything. It copies the two score files of each run
directory: atombench_scores.json, written by paper/numerics/compile_results.py (or by
results/retrieval_baseline), and atombench_metrics.json, the full metric suite of
AtomBench written by score_with_atombench.py. Running it again replaces the rows of
each run, so nothing is duplicated. Standard library only; runs on the login node.

To add an experiment: write a function that returns a list of (run directory, labels)
and add it to EXPERIMENTS. The labels are the columns listed in database.LABEL_COLUMNS.
"""
import sys
from pathlib import Path

import database

RESULTS = Path(__file__).resolve().parents[1]

# What a configuration puts in the prompt besides the stoichiometry.
HAS_SPACE_GROUP = {"formula": 0, "formula_spg": 1, "formula_signal": 0, "formula_signal_spg": 1}
HAS_SIGNAL = {"formula": 0, "formula_spg": 0, "formula_signal": 1, "formula_signal_spg": 1}


def experiment_1_runs():
    """results/experiment_1/<model_class>/<model_name>/<configuration>/<modality>"""
    sys.path.insert(0, str(RESULTS / "experiment_1"))
    from make_model_dirs import CONFIGURATIONS, MODALITIES, MODELS
    runs = []
    for model_class, model_name, repo_id, parameters_billion, _ in MODELS:
        for configuration in CONFIGURATIONS:
            for modality in MODALITIES:
                runs.append((RESULTS / "experiment_1" / model_class / model_name / configuration / modality, {
                    "model": repo_id,
                    "model_class": model_class,
                    "parameters_billion": parameters_billion,
                    "modality": modality,
                    "configuration": configuration,
                    "space_group_in_prompt": HAS_SPACE_GROUP[configuration],
                    "signal_in_prompt": HAS_SIGNAL[configuration],
                }))
    return runs


def experiment_3_runs():
    """results/experiment_3/<pair>/<arm>/<modality>/<configuration>"""
    sys.path.insert(0, str(RESULTS / "experiment_3"))
    from runs import all_runs
    runs = []
    for run in all_runs():
        runs.append((run["leaf"], {
            "model": run["model"],
            "modality": run["modality"],
            "configuration": run["configuration"],
            "space_group_in_prompt": HAS_SPACE_GROUP[run["configuration"]],
            "signal_in_prompt": HAS_SIGNAL[run["configuration"]],
            "pair": run["pair"],
            "arm": run["arm"],
            "representation": run["representation"],
        }))
    return runs


def retrieval_baseline_runs():
    """results/retrieval_baseline/atombench_runs/<lookup rule>/<modality>"""
    runs = []
    for run_directory in sorted((RESULTS / "retrieval_baseline" / "atombench_runs").glob("*/*")):
        if run_directory.is_dir():
            runs.append((run_directory, {
                "lookup_rule": run_directory.parent.name,
                "modality": run_directory.name,
            }))
    return runs


EXPERIMENTS = {
    "experiment_1": experiment_1_runs,
    "experiment_3": experiment_3_runs,
    "retrieval_baseline": retrieval_baseline_runs,
}


def main():
    which = sys.argv[1:] or list(EXPERIMENTS)
    connection = database.open_database()
    for experiment in which:
        runs = EXPERIMENTS[experiment]()
        with_scores, with_metrics = 0, 0
        for run_directory, labels in runs:
            has_scores, has_metrics = database.port_run(connection, experiment, run_directory, labels)
            with_scores += has_scores
            with_metrics += has_metrics
        print(f"{experiment}: {len(runs)} runs ported, {with_scores} have atombench_scores.json, "
              f"{with_metrics} have atombench_metrics.json")
    connection.close()
    print(f"database: {database.DATABASE_FILE}")


if __name__ == "__main__":
    main()
