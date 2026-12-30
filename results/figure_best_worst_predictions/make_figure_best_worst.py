"""The best and the worst crystal structure prediction of one run per dataset.

One row per dataset. The left half of a row shows the test material that the run predicted
best, and the right half shows the test material that the same run predicted worst. Every half
shows the experimental input, the true structure and the predicted structure.

The runs are those of Qwen3-8B whose prompt holds the stoichiometry and the experimental input,
without the space group. Every experimental input reaches this model as text (a list of lines,
peaks or atomic columns); the figure draws the full pattern or image that the text was made from.

The error is the AMD error of the project: the largest absolute difference between the two
average-minimum-distance vectors (k = 100), in Angstrom. It is read from the column amd_distance
of the table atombench_records, which holds all eight runs (the table material_errors has no STEM).

Reads   ../database/results.sqlite                                   the error of every prediction
        ../experiment_1/qwen3/.../formula_signal/<modality>/         the predictions csv of every run
        ../../datasets/crystal_pattern_pairs/<modality>.json         the experimental inputs
Writes  figure_best_worst_data.json                  the materials shown and their structures
        figure_best_worst.pdf and .png               the figure
        ../../paper/paper/figures/fig_best_worst.pdf       the copy for the supplementary information

The crystal structures are vector drawings in the style of the main text (../crystal_drawings/vector_crystal.py):
a bulk crystal is one conventional cell with thin cell lines, and a layer is three by three cells.

Run (needs ase and pymatgen, on the login node):
        /data/ccamp104/envs/crystal-drawings/bin/python make_figure_best_worst.py
"""
import base64
import csv
import io
import json
import re
import shutil
import sqlite3
import sys
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from ase.io import read
from PIL import Image
from pymatgen.symmetry.analyzer import SymmetryUndeterminedError

# The crystal structures are drawn with the same code as in the figures of the main text.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "crystal_drawings"))
from draw_shapes import draw_element_badge, draw_shapes
from vector_crystal import crystal_shapes, element_colour

HERE = Path(__file__).resolve().parent
REPOSITORY = HERE.parent.parent
DATABASE = REPOSITORY / "results" / "database" / "results.sqlite"
DATASETS = REPOSITORY / "datasets" / "crystal_pattern_pairs"
RUNS = "results/experiment_1/qwen3/Qwen3-8B-unsloth-bnb-4bit/formula_signal"
PAPER_COPY = REPOSITORY / "paper" / "paper" / "figures" / "fig_best_worst.pdf"

# One row per dataset: (name in the files, name in the figure, unit of the x-axis)
DATASET_ROWS = [
    ("nqr", "NQR", "MHz"),
    ("ir", "IR", "cm$^{-1}$"),
    ("raman", "Raman", "cm$^{-1}$"),
    ("ins", "INS", "cm$^{-1}$"),
    ("uvvis", "UV-Vis", "eV"),
    ("edos", "eDOS", "eV"),
    ("xrd", "XRD", r"2$\theta$ (deg)"),
    ("stem", "STEM", ""),
]

# First and last x value of the binned patterns, as given in the metadata of the dataset files.
X_RANGES = {"ir": (0, 2000), "raman": (50, 1000), "ins": (0, 1000), "uvvis": (0, 15), "edos": (-5, 10), "xrd": (0, 89.7)}

# Errors are compared after rounding to this many decimals, because differences near 1e-15
# are only rounding noise of the computer. Materials with equal errors count as a tie.
ERROR_DECIMALS = 6

# NQR lines are drawn as in Figure 2: Lorentzians of equal height on a log10 frequency axis.
NQR_HALF_WIDTH = 0.02
NQR_MARGIN = 1.6

# The layout of the figure, in inches.
WIDTH, HEIGHT = 6.5, 8.2
ROW_HEIGHT = 0.995
TOP = 0.2                          # space above the first row, for the column headings
HALF_STARTS = [0.27, 3.45]         # left edge of the two halves
PANEL_LEFTS = [0.0, 1.1, 2.08]     # input, true structure, predicted structure, from the edge of the half
PANEL_WIDTHS = [0.98, 0.94, 0.94]
COLUMN_HEADINGS = ["Experimental input", "True structure", "Predicted structure"]


# ---------- collect the materials ----------

def best_and_worst(run_directory):
    """Return (row number, error) of the lowest and the highest error of a run, and the number of ties for the best."""
    connection = sqlite3.connect(f"file:{DATABASE}?mode=ro", uri=True)
    scored = connection.execute(
        "SELECT row_number, amd_distance FROM atombench_records JOIN runs USING (run_id) "
        "WHERE run_directory = ? AND amd_distance IS NOT NULL ORDER BY row_number",
        (run_directory,),
    ).fetchall()
    connection.close()
    scored = [(row_number, round(error, ERROR_DECIMALS)) for row_number, error in scored]
    # min and max return the first of several equal entries, that is the first in the order of the csv.
    best = min(scored, key=lambda entry: entry[1])
    worst = max(scored, key=lambda entry: entry[1])
    ties = sum(error == best[1] for _, error in scored)
    return best, worst, ties


def collect():
    """Return one entry per half-row, in the order best, worst for every dataset."""
    entries = []
    for modality, _, _ in DATASET_ROWS:
        run_directory = f"{RUNS}/{modality}"
        config = json.loads((REPOSITORY / run_directory / "config.json").read_text())
        with open(REPOSITORY / run_directory / config["csv_out"], newline="") as file:
            predictions = list(csv.DictReader(file))
        records = json.loads((DATASETS / f"{modality}.json").read_text())["records"]
        records = {record["id"]: record for record in records}
        missing = [row["id"] for row in predictions if row["id"] not in records]
        print(f"{modality}: {len(predictions)} predictions, {len(missing)} without an experimental input {missing}")

        best, worst, ties = best_and_worst(run_directory)
        for which, (row_number, error) in [("best", best), ("worst", worst)]:
            row = predictions[row_number]
            entries.append({
                "dataset": modality,
                "which": which,
                "run_directory": run_directory,
                "id": row["id"],
                "formula": records[row["id"]]["formula"],
                "error_angstrom": error,
                "materials_tied_at_this_error": ties if which == "best" else 1,
                "target_poscar": row["target"].replace("\\n", "\n"),
                "predicted_poscar": row["prediction"].replace("\\n", "\n"),
                "experimental_input": records[row["id"]]["pattern"],
            })
    return entries


def save_data(entries):
    data = {
        "_meta": {
            "generated": str(date.today()),
            "made_by": "results/figure_best_worst_predictions/make_figure_best_worst.py",
            "error_angstrom": "column amd_distance of the table atombench_records in results/database/results.sqlite, "
                              f"rounded to {ERROR_DECIMALS} decimals; AMD error, k = 100",
            "ties": "when several materials tie at the best error, the first in the order of the predictions csv is shown",
            "experimental_input": "copied from datasets/crystal_pattern_pairs/<dataset>.json",
        },
        "panels": entries,
    }
    text = json.dumps(data, indent=1)
    # Put every list of plain numbers on one line, to keep the file short.
    text = re.sub(r"\[\s+([^\[\]{}\"]*?)\s+\]", lambda match: "[" + " ".join(match.group(1).split()) + "]", text)
    (HERE / "figure_best_worst_data.json").write_text(text + "\n")


# ---------- draw the experimental input ----------

def draw_nqr(ax, lines):
    """Draw the NQR lines of a material as a sum of Lorentzians of equal height."""
    frequencies = [line["frequency_MHz"] for line in lines]
    x_first, x_last = min(frequencies) / NQR_MARGIN, max(frequencies) * NQR_MARGIN
    x = np.logspace(np.log10(x_first), np.log10(x_last), 700)
    total = np.zeros(len(x))
    for frequency in frequencies:
        total += 1 / (1 + ((np.log10(x) - np.log10(frequency)) / NQR_HALF_WIDTH) ** 2)
    ax.plot(x, total / total.max(), color="0.15", linewidth=0.6)
    ax.fill_between(x, total / total.max(), color="0.15", alpha=0.15, linewidth=0)
    for line in lines:
        ax.text(line["frequency_MHz"], 1.04, line["element"], ha="center", va="bottom", fontsize=5)
    ax.set_xscale("log")
    ax.set_xlim(x_first, x_last)
    ax.set_ylim(0, 1.35)
    # Ticks at 1, 2 and 5 times the powers of ten, or at the powers of ten only on a wide axis.
    steps = (1, 2, 5) if x_last / x_first < 20 else (1,)
    ticks = [step * 10.0**power for power in range(-2, 5) for step in steps if x_first < step * 10.0**power < x_last]
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{tick:g}" for tick in ticks])
    ax.minorticks_off()


def draw_binned(ax, modality, pattern, x_first, x_last):
    """Draw a pattern that is a list of numbers, clipped at 0 and scaled to a largest value of 1."""
    intensity = np.clip(np.array(pattern, dtype=float), 0, None)
    intensity = intensity / intensity.max()
    x = np.linspace(x_first, x_last, len(intensity))
    if modality == "xrd":  # a simulated diffraction pattern is a set of sharp peaks, drawn as sticks
        peaks = intensity > 0
        ax.vlines(x[peaks], 0, intensity[peaks], color="0.15", linewidth=0.6)
    else:
        ax.plot(x, intensity, color="0.15", linewidth=0.6)
        ax.fill_between(x, intensity, color="0.15", alpha=0.15, linewidth=0)
    ax.set_xlim(x_first, x_last)
    ax.set_ylim(0, 1.05)


def draw_input(ax, modality, pattern, unit, x_range):
    if modality == "stem":  # the image is a PNG file written as base64 text
        image = np.asarray(Image.open(io.BytesIO(base64.b64decode(pattern))))
        ax.imshow(image, cmap="gray", vmin=0, vmax=255)
        ax.set_xticks([])
    elif modality == "nqr":
        draw_nqr(ax, pattern)
    else:
        draw_binned(ax, modality, pattern, *x_range)
    ax.set_yticks([])
    ax.tick_params(length=2, labelsize=5, pad=1)
    ax.set_xlabel(unit, fontsize=5, labelpad=0.5)


# ---------- draw the crystal structures ----------

def draw_pair(true_ax, predicted_ax, entry):
    """Draw the true and the predicted structure as in the main text, from the same direction and at the same scale."""
    true = read(io.StringIO(entry["target_poscar"]), format="vasp")
    predicted = read(io.StringIO(entry["predicted_poscar"]), format="vasp")
    # Only the STEM dataset holds two-dimensional layers. A layer is drawn as three by three cells, and a
    # bulk crystal as one conventional cell with thin lines, as in the main text.
    if entry["dataset"] == "stem":
        style = {"layer": True, "repeat": [3, 3, 1]}
    else:
        style = {"layer": False}
    try:
        drawings = [crystal_shapes(atoms, **style) for atoms in [true, predicted]]
    except SymmetryUndeterminedError:
        # pymatgen finds no conventional cell for a predicted structure whose atoms lie on top of each other.
        # Both structures are then drawn with the cell as it is written in the file.
        drawings = [crystal_shapes(atoms, conventional=False, **style) for atoms in [true, predicted]]
        print(f"{entry['dataset']} {entry['which']}: drawn with the cells as written, because no symmetry was found")
    # Both panels show a square of the same side length (in Angstrom), which gives the same scale.
    side = 1.08 * max(max(right - left, top - bottom) for left, right, bottom, top in [d["limits"] for d in drawings])
    for ax, drawing in zip([true_ax, predicted_ax], drawings):
        draw_shapes(ax, drawing, outline_width=0.25)
        left, right, bottom, top = drawing["limits"]
        ax.set_xlim((left + right - side) / 2, (left + right + side) / 2)
        ax.set_ylim((bottom + top - side) / 2, (bottom + top + side) / 2)


# ---------- put the figure together ----------

def write_elements(fig, x_right, y, poscar):
    """Write the elements of a material, each in a badge of the colour of its atoms, ending at x_right (inches)."""
    elements = list(dict.fromkeys(read(io.StringIO(poscar), format="vasp").get_chemical_symbols()))
    for number, element in enumerate(reversed(elements)):
        x = x_right - 0.08 - 0.19 * number
        draw_element_badge(fig, x / WIDTH, y, element, element_colour(element), 5, fig.transFigure)


def plot(entries):
    plt.rcParams.update({"font.size": 6, "axes.titlesize": 7, "pdf.fonttype": 42, "axes.linewidth": 0.5})
    fig = plt.figure(figsize=(WIDTH, HEIGHT))

    # The headings above the first row.
    for half, name in zip(HALF_STARTS, ["Best prediction", "Worst prediction"]):
        for left, width, heading in zip(PANEL_LEFTS, PANEL_WIDTHS, COLUMN_HEADINGS):
            fig.text((half + left + width / 2) / WIDTH, 1 - 0.2 / HEIGHT, heading, ha="center", fontsize=6)
        fig.text((half + 1.5) / WIDTH, 1 - 0.09 / HEIGHT, name, ha="center", fontsize=7, fontweight="bold")

    for number, entry in enumerate(entries):
        row, column = divmod(number, 2)
        modality, name, unit = DATASET_ROWS[row]
        row_top = HEIGHT - TOP - row * ROW_HEIGHT  # inches from the bottom of the figure
        half = HALF_STARTS[column]

        # The three panels of this half-row.
        axes = []
        for panel, (left, width) in enumerate(zip(PANEL_LEFTS, PANEL_WIDTHS)):
            bottom, height = (row_top - 0.8, 0.56) if panel == 0 else (row_top - 0.96, 0.74)
            if panel == 0 and modality == "stem":  # the image has no axis labels and can be larger
                bottom, height = row_top - 0.95, 0.73
            axes.append(fig.add_axes([(half + left) / WIDTH, bottom / HEIGHT, width / WIDTH, height / HEIGHT]))
        draw_input(axes[0], modality, entry["experimental_input"], unit, X_RANGES.get(modality))
        draw_pair(axes[1], axes[2], entry)

        # The text line above the panels: letter, formula, Average Minimum Distance and the colours of the elements.
        text_y = (row_top - 0.12) / HEIGHT
        fig.text((half - 0.02) / WIDTH, text_y, "ABCDEFGHIJKLMNOP"[number], fontsize=7, fontweight="bold", va="center")
        formula = re.sub(r"(\d+)", r"$_{\1}$", entry["formula"])
        fig.text((half + 0.13) / WIDTH, text_y, f"{formula}, Average Minimum Distance {entry['error_angstrom']:.2f} Å",
                 va="center")
        write_elements(fig, half + PANEL_LEFTS[2] + PANEL_WIDTHS[2], text_y, entry["target_poscar"])
        if column == 0:  # the name of the dataset, left of the row
            fig.text(0.1 / WIDTH, (row_top - 0.52) / HEIGHT, name, rotation=90, ha="center", va="center", fontsize=7)

    fig.savefig(HERE / "figure_best_worst.pdf")
    fig.savefig(HERE / "figure_best_worst.png", dpi=300)
    shutil.copyfile(HERE / "figure_best_worst.pdf", PAPER_COPY)


if __name__ == "__main__":
    entries = collect()
    save_data(entries)
    plot(entries)
    for entry in entries:
        print(f"{entry['dataset']:6s} {entry['which']:5s} {entry['formula']:8s} {entry['id']:30s} "
              f"{entry['error_angstrom']:.6f} A, tied at this error: {entry['materials_tied_at_this_error']}")
    print(f"written to {HERE} and {PAPER_COPY}")
