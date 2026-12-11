#!/usr/bin/env python3
"""Write PROGRESS.md: which runs of EXP1, EXP2 and EXP3 are complete.

Experiment numbers are the manuscript's:
    EXP1 = model size ladders                        = results/experiment_1
    EXP2 = vision versus text                        = results/experiment_3
    EXP3 = error histograms from sampled structures  = results/experiment_2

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
OUTPUT = REPO / "PROGRESS.md"

# The order of the modality columns in the manuscript.
MODALITIES = ["nqr", "ir", "raman", "ins", "uvvis", "edos", "xrd", "stem"]
MODALITY_LABELS = {"nqr": "NQR", "ir": "IR", "raman": "Raman", "ins": "INS",
                   "uvvis": "UV-Vis", "edos": "eDOS", "xrd": "XRD", "stem": "STEM"}
CONFIGURATION_LABELS = {
    "formula": "stoichiometry",
    "formula_spg": "stoichiometry + space group",
    "formula_signal": "stoichiometry + signal",
    "formula_signal_spg": "stoichiometry + signal + space group",
}
ARM_LABELS = {
    "llm_text": "text model, signal as text",
    "vlm_text": "vision model, signal as text",
    "vlm_image": "vision model, signal as an image",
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
# The four hypotheses of the manuscript and what the results say about each. This
# text is a summary of the results section of paper/main.tex. The script does not
# recompute these numbers: update the text here when the manuscript changes.
HYPOTHESES = [
    "## Hypotheses and results so far",
    "",
    "A summary of the results section of the manuscript (`paper/main.tex`). The numbers are the "
    "manuscript's and are not recomputed when this page is rewritten. CSP is crystal structure "
    "prediction, and ccRMSD is the root mean square over the test set of the average minimum "
    "distance between the predicted and the target crystal.",
    "",
    "| | question | hypothesis | result so far |",
    "|---|---|---|---|",
    "| 1 | Is a textual or a visual encoding of the characterization signal better for CSP? (EXP2) "
    "| Textual inputs improve reconstruction. "
    "| Holds for STEM and not for XRD. For Pixtral-12B the image gives a lower ccRMSD than the text "
    "for XRD (1.24 versus 1.37 Å) and a higher ccRMSD for STEM (1.33 versus 0.99 Å). On identical "
    "textual prompts a vision model and its text model perform the same: the median difference in "
    "ccRMSD is +0.01 Å over 17 comparisons. |",
    "| 2 | How does the number of parameters relate to accuracy? (EXP1) "
    "| Larger models are more accurate. "
    "| Supported, with a modest size of effect. The average Spearman rank correlation between ccRMSD "
    "and parameter count is -0.57 for the Qwen3 models (negative in 26 of 28 cases) and -0.56 for the "
    "Gemma-3 models (negative in 23 of 27 cases). With only the stoichiometry in the prompt, the median "
    "ccRMSD falls from 1.34 Å (Qwen3-0.6B) to 1.15 Å (Qwen3-14B) and from 1.33 Å (Gemma-3-270M) to "
    "1.07 Å (Gemma-3-12B). |",
    "| 3 | Does the space group in the prompt improve CSP? (EXP1) "
    "| It improves CSP for every modality. "
    "| Supported in the metrics that are sensitive to symmetry and not in ccRMSD. The fraction of test "
    "structures matched by pymatgen StructureMatcher rises in 54 of 56 pairs of model and dataset, by a "
    "median of 18 percentage points, and the mean absolute error of the lattice angles roughly halves. "
    "The median change in ccRMSD is +0.01 Å. |",
    "| 4 | Which modality improves CSP the most over the stoichiometry alone? (EXP1 and EXP2) "
    "| XRD and STEM, because they measure the atomic arrangement directly. "
    "| Supported. The XRD signal lowers ccRMSD for 7 of 8 models, by a median of 1.05 Å (the median "
    "over models falls from 2.80 to 1.65 Å). The STEM signal as text lowers ccRMSD by 0.36 to 0.46 Å "
    "and raises the matched fraction from 70-76% to 88-93%. For NQR, IR, Raman, INS, UV-Vis and eDOS "
    "the median change in ccRMSD is between +0.01 and +0.07 Å. |",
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
    for model_class, model_name, _, _, _ in experiment_1.MODELS:
        done = {}
        for configuration in experiment_1.CONFIGURATIONS:
            for modality in MODALITIES:
                leaf = EXPERIMENT_1 / model_class / model_name / configuration / modality
                done[configuration, modality] = is_complete(leaf)
                if done[configuration, modality]:
                    exp1_complete.setdefault(model_name, []).append((configuration, modality, leaf))
        exp1_sections.append((model_name, done))

    # EXP2: one table per model pair and way of giving the signal.
    exp2_sections = {}   # (pair, arm) -> done
    exp2_complete = {}   # (pair, arm) -> [(configuration, modality, run directory)]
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
        f"| EXP3, error histograms from sampled structures | `results/experiment_2` | {count(exp3_all)} |",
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
        "The vision model with the signal as an image has no runs without a signal, "
        "because those would repeat the runs of the vision model with the signal as text.",
        "",
        "| model | signal | complete runs |",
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
        "## AtomBench metrics of the complete runs",
        "",
        "One row per complete run of EXP1 and EXP2, read from the `atombench_metrics.json` of its "
        "run directory. A column name is the path of the number in the metrics of AtomBench. "
        "The sampled structures of EXP3 have not been scored with AtomBench.",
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
