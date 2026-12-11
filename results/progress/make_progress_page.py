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


def main():
    experiment_1 = load(EXPERIMENT_1 / "make_model_dirs.py")
    experiment_2 = load(EXPERIMENT_2 / "runs.py")
    experiment_3 = load(EXPERIMENT_3 / "runs.py")

    # EXP1: one table per model.
    exp1_sections = []   # (model name, done)
    for model_class, model_name, _, _, _ in experiment_1.MODELS:
        done = {}
        for configuration in experiment_1.CONFIGURATIONS:
            for modality in experiment_1.MODALITIES:
                leaf = EXPERIMENT_1 / model_class / model_name / configuration / modality
                done[configuration, modality] = is_complete(leaf)
        exp1_sections.append((model_name, done))

    # EXP2: one table per model pair and way of giving the signal.
    exp2_sections = {}   # (pair, arm) -> done
    for run in experiment_3.all_runs():
        done = exp2_sections.setdefault((run["pair"], run["arm"]), {})
        done[run["configuration"], run["modality"]] = is_complete(run["leaf"])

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

    OUTPUT.write_text("\n".join(lines) + "\n")
    print(f"EXP1: {count(exp1_all)} runs complete")
    print(f"EXP2: {count(exp2_all)} runs complete")
    print(f"EXP3: {count(exp3_all)} runs complete")
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
