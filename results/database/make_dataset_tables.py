"""Write three tables with one column or one row per dataset from results.sqlite.

    conda activate atomgpt && python make_dataset_tables.py

Writes into paper/paper/tables/:

    main_best_per_dataset.tex     main text: one column per dataset with the best population evaluation
                                  of that dataset. "Best" means the lowest ccRMSD (set in BEST_BY) among
                                  the population evaluations of EXP1 and EXP2 on the dataset whose prompt
                                  contains the experimental input.
    appendix_splits.tex           supplementary information: the number of structures in each dataset
                                  and split, for each experiment.
    appendix_ccrmsd_per_model.tex supplementary information: ccRMSD of every model with the
                                  stoichiometry and the experimental input in the prompt.

The numbers of EXP1 and EXP2 come from the table atombench_metrics of the database. The splits of
EXP2 come from datasets/experiment_3/<dataset>/materials.json.
"""
import json
import sqlite3

import database
from make_appendix_tables import (ARM_NAMES, ARMS, DATABASE, MODALITIES, MODALITY_NAMES, MODEL_CLASSES, PAIRS, TABLES,
                                  model_name, read_runs, show)

# The population evaluation shown for a dataset is the one with the smallest value of this metric.
BEST_BY = "ccRMSD.value"
# A model name that is broken over several lines is set in 7 pt type with 6.6 pt from line to line.
MODEL_NAME_SIZE = r"{\fontsize{7}{6.6}\selectfont "

CCRMSD = "ccRMSD.value"
MAE_A = "MAE.average_mae.a"
MATCH_RATE = "RMSE.AtomGen.match_rate_test_set"
MEAN_RMSD = "RMSE.AtomGen.mean_cartesian_rms_angstrom"

# The splits of EXP1 (train, validation, test), as in the dataset files that the models were fine-tuned on.
SPLITS_EXP1 = {"nqr": (8769, 1096, 1097), "ir": (3844, 480, 481), "raman": (4059, 507, 508), "ins": (11395, 1424, 1425),
               "uvvis": (5644, 705, 707), "edos": (12800, 1600, 1600), "xrd": (12800, 1600, 1600), "stem": (2805, 350, 352)}
# EXP3: the number of test structures for which sampled predictions were scored.
EXP3_IMAGE_DATASETS = {"xrd": 2, "stem": 2}                                        # Qwen3-VL-8B, fine-tuned in EXP2
EXP3_TEXT_DATASETS = {modality: 10 for modality in MODALITIES if modality != "stem"}  # Qwen3-4B and Gemma-3-4B, fine-tuned in EXP1


def count(number):
    return f"{number:,}".replace(",", "{,}")


def splits_exp2():
    """(train, validation, test) of every dataset of EXP2."""
    splits = {}
    for modality in MODALITIES:
        file = database.REPO / "datasets" / "experiment_3" / modality / "materials.json"
        sizes = json.loads(file.read_text())["splits"]
        splits[modality] = tuple(len(sizes[name]) if isinstance(sizes[name], list) else sizes[name]
                                 for name in ["train", "validation", "test"])
    return splits


def name_in_the_main_text(repo_id):
    """'unsloth/gemma-3-12b-it-unsloth-bnb-4bit' -> 'Gemma-3-12B', 'Qwen3-VL-8B-Instruct' -> 'Qwen3-VL-8B'."""
    name = model_name(repo_id).replace("-Instruct", "")
    if name.startswith("gemma"):
        name = "Gemma-3-" + name.split("-")[2].upper()
    return name


def write_best_per_dataset(runs, splits):
    """One column per dataset, one row per quantity of the best population evaluation of that dataset."""
    best = {}
    for modality in MODALITIES:
        # Only population evaluations whose prompt contains the experimental input (as text or as an image) can be chosen.
        candidates = [run for run in runs if run["modality"] == modality and run["signal_in_prompt"]]
        best[modality] = min(candidates, key=lambda run: run["metrics"][BEST_BY])
        assert splits[best[modality]["experiment"]][modality][2] == best[modality]["metrics"]["counts.n_test"]
        print(modality, len(candidates), "candidates, chosen:", best[modality]["run_directory"])

    def row(label, cell):
        return label + " & " + " & ".join(cell(best[modality], modality) for modality in MODALITIES) + r" \\"

    def split_size(position):
        return lambda run, modality: count(splits[run["experiment"]][modality][position])

    lines = [
        r"\begin{tabular}{l" + r">{\centering\arraybackslash}p{0.076\linewidth}" * len(MODALITIES) + "}",
        " & " + " & ".join(MODALITY_NAMES[modality] for modality in MODALITIES) + r" \\",
        r"\midrule",
        row("Train", split_size(0)),
        row("Test", split_size(2)),
        row("Val", split_size(1)),
        r"\addlinespace",
        row(r"ccRMSD (\AA)", lambda run, modality: show(run["metrics"][CCRMSD], 2)),
        row(r"MAE-$a$ (\AA)", lambda run, modality: show(run["metrics"][MAE_A], 2)),
        row(r"Match Rate (\%)", lambda run, modality: show(100 * run["metrics"][MATCH_RATE], 1)),
        row(r"Mean RMSD (\AA)", lambda run, modality: show(run["metrics"][MEAN_RMSD], 3)),
        r"\midrule",      # a thin rule above the row of the models; the table has no rule below it
        # A long model name may break after a hyphen, because the columns are narrow.
        row("Model", lambda run, modality: MODEL_NAME_SIZE + name_in_the_main_text(run["model"]) + r"\par}"),
        r"\end{tabular}",
    ]
    (TABLES / "main_best_per_dataset.tex").write_text("\n".join(lines) + "\n")
    print("wrote", TABLES / "main_best_per_dataset.tex")


def write_splits(splits):
    def row(label, values):
        return r"\hspace{1em}" + label + " & " + " & ".join(values) + r" \\"

    def split_rows(sizes):
        return [row("Total", [count(sum(sizes[m])) for m in MODALITIES])] + [
            row(label, [count(sizes[m][i]) for m in MODALITIES]) for i, label in enumerate(["Train", "Val", "Test"])]

    def group(title):
        return r"\multicolumn{9}{l}{" + title + r"} \\"

    lines = [r"\begin{tabular}{lrrrrrrrr}", " & " + " & ".join(MODALITY_NAMES[m] for m in MODALITIES) + r" \\", r"\midrule",
             group("EXP1")] + split_rows(splits["experiment_1"])
    lines += [r"\midrule", group("EXP2")] + split_rows(splits["experiment_3"])
    lines += [r"\midrule", group("EXP3, Qwen3-VL-8B fine-tuned in EXP2"),
              row("Train", [count(splits["experiment_3"][m][0]) if m in EXP3_IMAGE_DATASETS else "--" for m in MODALITIES]),
              row("Test structures sampled", [str(EXP3_IMAGE_DATASETS.get(m, "--")) for m in MODALITIES])]
    lines += [r"\midrule", group("EXP3, Qwen3-4B and Gemma-3-4B fine-tuned in EXP1"),
              row("Train", [count(splits["experiment_1"][m][0]) if m in EXP3_TEXT_DATASETS else "--" for m in MODALITIES]),
              row("Test structures sampled", [str(EXP3_TEXT_DATASETS.get(m, "--")) for m in MODALITIES])]
    lines += [r"\bottomrule", r"\end{tabular}"]
    (TABLES / "appendix_splits.tex").write_text("\n".join(lines) + "\n")
    print("wrote", TABLES / "appendix_splits.tex")


def write_ccrmsd_per_model(runs):
    """One row per model with the stoichiometry and the experimental input in the prompt (no space group)."""
    runs = [run for run in runs if run["configuration"] == "formula_signal"]
    lines = [r"\begin{tabular}{llrrrrrrrr}",
             "Model & Input as & " + " & ".join(MODALITY_NAMES[m] for m in MODALITIES) + r" \\", r"\midrule"]

    def cells(rows):
        by_dataset = {run["modality"]: run["metrics"][CCRMSD] for run in rows}
        return " & ".join(show(by_dataset.get(m), 2) for m in MODALITIES)

    # EXP1: the two size ladders, from the smallest to the largest model.
    for i, model_class in enumerate(MODEL_CLASSES):
        if i > 0:
            lines.append(r"\addlinespace")
        ladder = [run for run in runs if run["experiment"] == "experiment_1" and run["model_class"] == model_class]
        for model in sorted({(run["parameters_billion"], run["model"]) for run in ladder}):
            lines.append(f"{model_name(model[1])} & text & " + cells([run for run in ladder if run["model"] == model[1]]) + r" \\")
    # EXP2: the three pairs of a language model and a vision-language model.
    lines.append(r"\midrule")
    for i, pair in enumerate(PAIRS):
        if i > 0:
            lines.append(r"\addlinespace")
        for arm in ARMS:
            rows = [run for run in runs if run["experiment"] == "experiment_3" and run["pair"] == pair and run["arm"] == arm]
            lines.append(f"{model_name(rows[0]['model'])} & {ARM_NAMES[arm]} & " + cells(rows) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (TABLES / "appendix_ccrmsd_per_model.tex").write_text("\n".join(lines) + "\n")
    print("wrote", TABLES / "appendix_ccrmsd_per_model.tex")


def main():
    connection = sqlite3.connect(DATABASE)
    runs = read_runs(connection, "experiment_1") + read_runs(connection, "experiment_3")
    splits = {"experiment_1": SPLITS_EXP1, "experiment_3": splits_exp2()}
    write_best_per_dataset(runs, splits)
    write_splits(splits)
    write_ccrmsd_per_model(runs)


if __name__ == "__main__":
    main()
