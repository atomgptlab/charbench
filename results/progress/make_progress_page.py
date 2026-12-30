#!/usr/bin/env python3
"""Write PROGRESS.md: which runs of EXP1, EXP2 and EXP3 are complete.

Experiment numbers are the manuscript's:
    EXP1 = model size ladders                        = results/experiment_1
    EXP2 = vision versus text                        = results/experiment_3
    EXP3 = error histograms from sampled structures  = results/experiment_2
                                                       and results/experiment_2_images (Qwen3-VL-8B)

A run of EXP1 or EXP2 is complete when its predictions csv and its .misses.csv
together hold one row per test record. A run of EXP3 is complete when its
samples/summary.json exists. These are the rules that the submit scripts of the
experiments use to skip a finished run. A complete run is shown as a checkmark,
any other run as a hyphen.

    python3 results/progress/make_progress_page.py

Only the standard library is needed. Commit and push PROGRESS.md to update the
page on GitHub.
"""
import csv
import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
EXPERIMENT_1 = REPO / "results" / "experiment_1"
EXPERIMENT_2 = REPO / "results" / "experiment_2"
EXPERIMENT_3 = REPO / "results" / "experiment_3"
EXPERIMENT_3_IMAGES = REPO / "results" / "experiment_2_images"      # EXP3 of the manuscript with Qwen3-VL-8B
OUTPUT = REPO / "PROGRESS.md"

# The order of the modality columns in the manuscript.
MODALITIES = ["nqr", "ir", "raman", "ins", "uvvis", "edos", "xrd", "stem"]
MODALITY_LABELS = {"nqr": "NQR", "ir": "IR", "raman": "Raman", "ins": "INS",
                   "uvvis": "UV-Vis", "edos": "eDOS", "xrd": "XRD", "stem": "STEM"}
CONFIGURATION_LABELS = {
    "formula": "stoichiometry",
    "formula_spg": "stoichiometry + space group",
    "formula_signal": "stoichiometry + experimental input",
    "formula_signal_spg": "stoichiometry + experimental input + space group",
}
ARM_LABELS = {
    "llm_text": "text model, experimental input as text",
    "vlm_text": "vision model, experimental input as text",
    "vlm_image": "vision model, experimental input as an image",
}
# The AtomBench metrics shown for each complete run of EXP1 and EXP2. A name is the
# path of the number in the "metrics" block of the run's atombench_metrics.json,
# joined by dots (the same names as in results/database). That file holds more
# (medians, errors by crystal system, one record per test structure).
METRICS = [
    "counts.n_test", "counts.by_status.scored",
    "ccRMSD.value", "ccRMSD.mean", "PDD.root_mean_square",
    "RMSE.AtomGen.match_rate_test_set", "RMSE.AtomGen.mean_cartesian_rms_angstrom",
    "RMSE.strict.match_rate_test_set", "RMSE.strict.mean_cartesian_rms_angstrom",
    "space_group.match_rate_test_set", "composition.match_rate_test_set",
    "MAE.average_mae.a", "MAE.average_mae.b", "MAE.average_mae.c",
    "MAE.average_mae.alpha", "MAE.average_mae.beta", "MAE.average_mae.gamma",
    "KLD.a", "KLD.b", "KLD.c", "KLD.alpha", "KLD.beta", "KLD.gamma",
    "density.mean", "volume_per_atom.mean",
    "aligned.aligned_rmse.mean", "aligned.chamfer.mean", "aligned.hausdorff.mean",
    "aligned.sinkhorn.mean", "aligned.matched_fraction.mean",
    "XRD.wasserstein.mean", "XRD.rwp.mean",
]
# The four questions of the manuscript (paper/main.tex), their hypotheses and the final results.
# The numbers are those of the Results section of the manuscript and come from
# results/database/manuscript_numbers.json (all 528 scored runs of EXP1 and EXP2).
# The script does not recompute them: update the text here after a new analysis.
HYPOTHESES = [
    "## Hypotheses and final results",
    "",
    "Final results of 2026-12-23, from all 528 scored runs of EXP1 and EXP2 "
    "(`results/database/manuscript_numbers.json`, and the Results section of the manuscript). "
    "Each setting has one training run. A pair is two runs that are equal in everything except the one "
    "thing named. The match rate is the percentage of test structures matched by the StructureMatcher "
    "of pymatgen, and ccRMSD is the root mean square of the reconstruction error over the test set. "
    "Six runs have a ccRMSD above 15 Å, so medians are compared.",
    "",
    "| | question | hypothesis | final result |",
    "|---|---|---|---|",
    "| 1 | Is the experimental input better given as text or as an image? (EXP2) "
    "| Textual inputs improve reconstruction. "
    "| Not supported. Over 48 pairs of the same vision model on the same dataset, the image gives the "
    "higher match rate in 25 pairs and the text in 22 (medians 30.5% and 30.7%). The image gives the "
    "lower ccRMSD in 34 pairs (median 1.11 Å against 1.16 Å for the text). |",
    "| 2 | How does CSP accuracy depend on the number of model parameters? (EXP1) "
    "| Larger models are more accurate. "
    "| Supported. The Spearman correlation between ccRMSD and the number of parameters is -0.30 for the "
    "Qwen3 size ladder (160 runs) and -0.45 for the Gemma-3 size ladder (128 runs), both with p < 0.001. "
    "The match rate rises with the number of parameters, with a correlation of +0.15 (p = 0.053) for "
    "Qwen3 and +0.26 (p = 0.003) for Gemma-3, which is 6.1 and 9.7 percentage points per tenfold "
    "increase of the number of parameters. |",
    "| 3 | Does the space group in the prompt improve CSP performance? (EXP1 and EXP2) "
    "| It improves CSP for every modality. "
    "| Supported for the match rate. Over 264 pairs, the space group gives the higher match rate in 252 "
    "pairs (median 25.6% without and 44.8% with the space group), and in at least 91% of the pairs of "
    "every dataset. ccRMSD is lower with the space group in 151 pairs (median 1.25 Å without and 1.18 Å "
    "with). The RMSD of the matched structures is slightly higher with the space group (median 0.096 Å "
    "without and 0.102 Å with), because more structures are matched. |",
    "| 4 | Which experimental input gives the greatest improvement over the stoichiometry alone? (EXP1 and EXP2) "
    "| XRD and STEM, because they measure the atomic arrangement directly. "
    "| Supported. Over 36 pairs per dataset (288 pairs), the experimental input changes the median match "
    "rate by +3.1 percentage points for STEM and +2.4 for XRD, and the median ccRMSD by -0.23 Å for STEM "
    "(1.38 to 1.13 Å) and -0.12 Å for XRD (1.57 to 1.30 Å). For the other six datasets the median change "
    "is never more than +1.4 percentage points in the match rate or -0.08 Å in ccRMSD. |",
    "",
    "The fifth question, how the distribution of sampled structures responds to the experimental input, is "
    "answered by EXP3. For the four test structures of Figure 4 of the manuscript (Qwen3-VL-8B, 100 sampled "
    "predictions per histogram), the image lowers the entropy of the error histogram in all four cases "
    "(MgCl2 2.77 to 2.30, PtS2 3.15 to 2.75, Sn 3.05 to 1.88, ZrN 2.15 to 1.70), and it lowers the mean "
    "error clearly only for PtS2 (1.61 to 0.85 Å; MgCl2 0.80 to 0.76 Å, Sn 1.86 to 1.75 Å, ZrN 0.49 to 0.57 Å).",
    "",
    "**Compute cost:** the 528 population evaluations took 2,674 GPU hours of fine-tuning and test-set "
    "generation (`results/compute_cost/compute_cost.json`).",
    "",
    "## Which runs are complete",
    "",
]
COMPLETE = "✓"
INCOMPLETE = "-"

csv.field_size_limit(sys.maxsize)


def load(path):
    """Import a Python file by its path (both experiments have a runs.py)."""
    spec = importlib.util.spec_from_file_location(path.stem + "_" + path.parent.name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def data_rows(path):
    if not path.exists():
        return 0
    with path.open(newline="") as f:
        return max(sum(1 for _ in csv.reader(f)) - 1, 0)


def is_complete(leaf):
    """True when the run directory holds one row per test record."""
    config_file = leaf / "config.json"
    if not config_file.exists():
        return False
    config = json.loads(config_file.read_text())
    predictions = leaf / Path(config["csv_out"]).name
    written = data_rows(predictions) + data_rows(predictions.with_suffix(".misses.csv"))
    return written >= config["num_test"]


def table(configurations, done):
    """One Markdown table: a row per information configuration, a column per modality.

    done maps (configuration, modality) to True or False.
    """
    modalities = [m for m in MODALITIES if (configurations[0], m) in done]
    lines = ["| information configuration | " + " | ".join(MODALITY_LABELS[m] for m in modalities) + " |",
             "|---|" + ":-:|" * len(modalities)]
    for configuration in configurations:
        marks = [COMPLETE if done[configuration, modality] else INCOMPLETE for modality in modalities]
        lines.append(f"| {CONFIGURATION_LABELS[configuration]} | " + " | ".join(marks) + " |")
    return lines


def count(done):
    return f"{sum(done.values())} of {len(done)}"


def dataset_sizes_table(runs):
    """One Markdown table: a row per modality, a column per split of the dataset.

    runs is a list of (modality, run directory). The sizes are the num_train,
    num_val and num_test of the run's config.json. Within one experiment every
    run of a modality has the same sizes, so one run per modality is read.
    """
    sizes = {}   # modality -> (training, validation, test)
    for modality, leaf in runs:
        config_file = leaf / "config.json"
        if modality not in sizes and config_file.exists():
            config = json.loads(config_file.read_text())
            sizes[modality] = (config["num_train"], config["num_val"], config["num_test"])

    lines = ["| modality | training | validation | test | total |",
             "|---|--:|--:|--:|--:|"]
    for modality in MODALITIES:
        if modality in sizes:
            training, validation, test = sizes[modality]
            total = training + validation + test
            lines.append(f"| {MODALITY_LABELS[modality]} | {training:,} | {validation:,} "
                         f"| {test:,} | {total:,} |")
    return lines


def lookup(metrics, name):
    """The number at a dotted name, for example "RMSE.AtomGen.match_rate_test_set"."""
    value = metrics
    for key in name.split("."):
        value = value[key]
    return value


def metrics_table(runs):
    """One Markdown table: a row per complete run, a column per AtomBench metric.

    runs is a list of (configuration, modality, run directory). A run without
    atombench_metrics.json (complete, but not scored yet) gets a row of hyphens.
    """
    lines = ["| information configuration | modality | " + " | ".join(METRICS) + " |",
             "|---|---|" + "--:|" * len(METRICS)]
    for configuration, modality, leaf in runs:
        metrics_file = leaf / "atombench_metrics.json"
        if metrics_file.exists():
            metrics = json.loads(metrics_file.read_text())["metrics"]
            values = [lookup(metrics, name) for name in METRICS]
            # AtomBench gives no number where it has nothing to average (for example
            # the mean RMS of the matched structures when no structure matched).
            values = [INCOMPLETE if value is None else f"{value:.4g}" for value in values]
        else:
            values = [INCOMPLETE] * len(METRICS)
        lines.append(f"| {CONFIGURATION_LABELS[configuration]} | {MODALITY_LABELS[modality]} | "
                     + " | ".join(values) + " |")
    return lines


def main():
    experiment_1 = load(EXPERIMENT_1 / "make_model_dirs.py")
    experiment_2 = load(EXPERIMENT_2 / "runs.py")
    experiment_3 = load(EXPERIMENT_3 / "runs.py")

    # EXP1: one table per model.
    exp1_sections = []   # (model name, done)
    exp1_complete = {}   # model name -> [(configuration, modality, run directory)]
    exp1_runs = []       # (modality, run directory), for the table of dataset sizes
    for model_class, model_name, _, _, _ in experiment_1.MODELS:
        done = {}
        for configuration in experiment_1.CONFIGURATIONS:
            for modality in MODALITIES:
                leaf = EXPERIMENT_1 / model_class / model_name / configuration / modality
                exp1_runs.append((modality, leaf))
                done[configuration, modality] = is_complete(leaf)
                if done[configuration, modality]:
                    exp1_complete.setdefault(model_name, []).append((configuration, modality, leaf))
        exp1_sections.append((model_name, done))

    # EXP2: one table per model pair and way of giving the signal.
    exp2_sections = {}   # (pair, arm) -> done
    exp2_complete = {}   # (pair, arm) -> [(configuration, modality, run directory)]
    exp2_runs = [(run["modality"], run["leaf"]) for run in experiment_3.all_runs()]
    for run in experiment_3.all_runs():
        done = exp2_sections.setdefault((run["pair"], run["arm"]), {})
        done[run["configuration"], run["modality"]] = is_complete(run["leaf"])
        if done[run["configuration"], run["modality"]]:
            exp2_complete.setdefault((run["pair"], run["arm"]), []).append(
                (run["configuration"], run["modality"], run["leaf"]))

    # EXP3: one table per model.
    exp3_sections = {}   # model name -> done
    for run in experiment_2.all_runs():
        done = exp3_sections.setdefault(run["model_name"], {})
        done[run["configuration"], run["modality"]] = (run["dir"] / "samples" / "summary.json").exists()

    # EXP3 with Qwen3-VL-8B: one sampling run per dataset, with and without the image.
    exp3_images = {(modality, run): (EXPERIMENT_3_IMAGES / modality / run / "samples" / "summary.json").exists()
                   for modality in ["stem", "xrd"] for run in ["without_image", "with_image"]}

    exp1_all = {(name, *key): value for name, done in exp1_sections for key, value in done.items()}
    exp2_all = {(*section, *key): value for section, done in exp2_sections.items() for key, value in done.items()}
    exp3_all = {(name, *key): value for name, done in exp3_sections.items() for key, value in done.items()}

    lines = [
        "# Progress of the experiment runs",
        "",
        f"Written by `results/progress/make_progress_page.py` on {datetime.now():%Y-%m-%d at %H:%M}.",
        "",
        *HYPOTHESES,
        f"{COMPLETE} means the run is complete and {INCOMPLETE} means the run is not complete. "
        "A run of EXP1 or EXP2 is complete when its predictions file and its misses file together "
        "hold one row per test record. A run of EXP3 is complete when its `samples/summary.json` exists.",
        "",
        "| experiment | directory | complete runs |",
        "|---|---|---|",
        f"| EXP1, model size ladders | `results/experiment_1` | {count(exp1_all)} |",
        f"| EXP2, vision versus text | `results/experiment_3` | {count(exp2_all)} |",
        f"| EXP3, error histograms from sampled structures, text models | `results/experiment_2` | {count(exp3_all)} |",
        f"| EXP3, error histograms from sampled structures, Qwen3-VL-8B | `results/experiment_2_images` | {count(exp3_images)} |",
        "",
        "## Dataset sizes",
        "",
        "The number of crystal structures in the training, validation and test split of each "
        "modality, as the runs use them (`num_train`, `num_val` and `num_test` of the `config.json` "
        "of a run). Within one experiment the sizes are the same for every model and every "
        "information configuration.",
        "",
        "### EXP1 dataset sizes (`datasets/experiment_1`)",
        "",
        *dataset_sizes_table(exp1_runs),
        "",
        "### EXP2 dataset sizes (`datasets/experiment_3`)",
        "",
        *dataset_sizes_table(exp2_runs),
        "",
        "### EXP3 dataset sizes",
        "",
        "EXP3 trains no model. Each run of the text models takes the model that EXP1 trained on the dataset above and "
        f"samples crystal structures for {experiment_2.MATERIALS_PER_MODALITY} materials of the EXP1 "
        f"test split, until {experiment_2.NUM_PARSED} sampled texts can be read as a crystal "
        f"structure or {experiment_2.MAX_OUTPUTS} texts have been sampled for the material.",
        "",
        "| modality | test materials sampled |",
        "|---|--:|",
        *[f"| {MODALITY_LABELS[m]} | {experiment_2.MATERIALS_PER_MODALITY} |"
          for m in MODALITIES if m in experiment_2.MODALITIES],
        "",
        "## EXP1: model size ladders",
        "",
        "| model | complete runs |",
        "|---|---|",
    ]
    lines += [f"| {name} | {count(done)} |" for name, done in exp1_sections]
    for name, done in exp1_sections:
        lines += ["", f"### {name} ({count(done)})", ""]
        lines += table(experiment_1.CONFIGURATIONS, done)

    lines += [
        "",
        "## EXP2: vision versus text",
        "",
        "The vision model with the experimental input as an image has no runs without an experimental input, "
        "because those would repeat the runs of the vision model with the experimental input as text.",
        "",
        "| model | experimental input | complete runs |",
        "|---|---|---|",
    ]
    for (pair, arm), done in exp2_sections.items():
        which_model = experiment_3.ARMS[arm][0]
        model = experiment_3.PAIRS[pair][which_model].split("/")[-1]
        lines.append(f"| {model} | {ARM_LABELS[arm]} | {count(done)} |")
    for (pair, arm), done in exp2_sections.items():
        which_model = experiment_3.ARMS[arm][0]
        model = experiment_3.PAIRS[pair][which_model].split("/")[-1]
        configurations = [c for c in experiment_3.CONFIGURATIONS if (c, MODALITIES[0]) in done]
        lines += ["", f"### {model}: {ARM_LABELS[arm]} ({count(done)})", ""]
        lines += table(configurations, done)

    lines += [
        "",
        "## EXP3: error histograms from sampled structures",
        "",
        "| model | complete runs |",
        "|---|---|",
    ]
    lines += [f"| {name} | {count(done)} |" for name, done in exp3_sections.items()]
    for name, done in exp3_sections.items():
        lines += ["", f"### {name} ({count(done)})", ""]
        lines += table(experiment_2.CONFIGURATIONS, done)

    lines += [
        "",
        f"### Qwen3-VL-8B with the LoRA weights of EXP2 ({count(exp3_images)})",
        "",
        "Each run samples predictions for three candidate test structures of the dataset (MgCl2, PtS2 and MoSSe for "
        "STEM; ZrN, Sn and BaF2 for XRD), until 100 sampled texts can be read as a crystal structure or 200 texts "
        "have been sampled. Figure 4 of the manuscript shows MgCl2, PtS2, Sn and ZrN.",
        "",
        "| dataset | prompt with the stoichiometry | prompt with the stoichiometry and the image |",
        "|---|---|---|",
    ]
    for modality in ["stem", "xrd"]:
        marks = [COMPLETE if exp3_images[modality, run] else INCOMPLETE for run in ["without_image", "with_image"]]
        lines.append(f"| {MODALITY_LABELS[modality]} | {marks[0]} | {marks[1]} |")

    lines += [
        "",
        "## AtomBench metrics of the complete runs",
        "",
        "One row per complete run of EXP1 and EXP2, read from the `atombench_metrics.json` of its "
        "run directory. A column name is the path of the number in the metrics of AtomBench. "
        "The sampled structures of EXP3 are not scored with AtomBench. Each of them is scored with the "
        "average minimum distance to the true structure (`results/experiment_2/errors.csv` and "
        "`results/experiment_2_images/errors.csv`).",
    ]
    for name, _ in exp1_sections:
        if name in exp1_complete:
            lines += ["", f"### EXP1 metrics: {name}", ""]
            lines += metrics_table(exp1_complete[name])
    for (pair, arm), runs in exp2_complete.items():
        which_model = experiment_3.ARMS[arm][0]
        model = experiment_3.PAIRS[pair][which_model].split("/")[-1]
        lines += ["", f"### EXP2 metrics: {model}, {ARM_LABELS[arm]}", ""]
        lines += metrics_table(runs)

    OUTPUT.write_text("\n".join(lines) + "\n")
    print(f"EXP1: {count(exp1_all)} runs complete")
    print(f"EXP2: {count(exp2_all)} runs complete")
    print(f"EXP3: {count(exp3_all)} runs complete")
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
