#!/usr/bin/env python3
"""Draw the error histograms of all six candidate materials, so that two can be chosen.

    conda activate atomgpt && python preview_histograms.py

Reads errors.csv (written by score_samples.py) and writes preview_histograms.png and
../../paper/figures/fig_candidate_histograms.pdf, the copy for the supplementary information.
One panel per material: the AMD errors of the 100 sampled structures from the
Qwen3-VL-8B instance trained without the image and from the instance trained
with the image.

Each histogram is drawn as a continuous curve: every sampled structure adds one Gaussian
at its error, with a standard deviation equal to the bin width of the histograms
(0.1 angstrom). The curve is normalized like the histogram of the manuscript, whose bars
are the shares n_i / R of the sampled structures in each bin of 0.1 angstrom and sum to 1:
the height of the curve is the probability that an error falls into a bin of 0.1 angstrom
at that place, so it never exceeds 1. An error cannot be negative, so the part of a
Gaussian that falls below zero is folded back to the positive side.

Each panel gives two numbers per run, as defined in the manuscript: the mean error
(the mean of the 100 errors) and the Shannon entropy H = -sum_i (n_i / R) ln(n_i / R) of the
histogram with bins of 0.1 angstrom, where n_i is the number of errors in bin i and R = 100.
"""
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
BIN_WIDTH = 0.1  # angstrom; also the standard deviation of the Gaussian of one sampled structure
NAMES = {
    "MgCl2-85b63b2e4472_1x1x1_001": "MgCl$_2$ (STEM)",
    "PtS2-b4af6c0363a1_1x1x1_001": "PtS$_2$ (STEM)",
    "MoSSe-de7ac5fc6945_1x1x1_001": "MoSSe (STEM)",
    "JVASP-19679": "ZrN, rock salt (XRD)",
    "JVASP-1008": "Sn, diamond cubic (XRD)",
    "JVASP-34498": "BaF$_2$, orthorhombic (XRD)",
}
COLOURS = {"without_image": "#4477aa", "with_image": "#ee6677"}
LABELS = {"without_image": "stoichiometry", "with_image": "stoichiometry and image"}


def continuous_histogram(errors, x):
    """The normalized histogram of the errors as a continuous curve: the probability per bin of BIN_WIDTH."""
    errors = np.asarray(errors)[:, None]
    gaussians = np.exp(-0.5 * ((x - errors) / BIN_WIDTH) ** 2) + np.exp(-0.5 * ((x + errors) / BIN_WIDTH) ** 2)
    density = gaussians.sum(axis=0) / (BIN_WIDTH * np.sqrt(2 * np.pi)) / len(errors)     # area 1
    return density * BIN_WIDTH


def shannon_entropy(errors):
    """The Shannon entropy of the histogram of the errors with bins of BIN_WIDTH, with the natural logarithm."""
    counts = np.bincount(np.floor(np.asarray(errors) / BIN_WIDTH).astype(int))
    shares = counts[counts > 0] / len(errors)
    return float(-(shares * np.log(shares)).sum())


def main():
    errors = {}
    with (HERE / "errors.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            if row["amd_error"]:
                errors.setdefault((row["id"], row["run"]), []).append(float(row["amd_error"]))

    fig, axes = plt.subplots(2, 3, figsize=(11, 6.2))
    for number, (ax, (material, name)) in enumerate(zip(axes.ravel(), NAMES.items())):
        largest = max(max(errors[material, run]) for run in COLOURS)
        x = np.linspace(0, largest + 3 * BIN_WIDTH, 1000)
        for line, (run, colour) in enumerate(COLOURS.items()):
            values = errors[material, run]
            curve = continuous_histogram(values, x)
            ax.fill_between(x, curve, color=colour, alpha=0.35, linewidth=0)
            ax.plot(x, curve, color=colour, linewidth=1.2, label=LABELS[run] if number == 0 else None)
            # The mean error and the entropy of each run, written in the colour of its curve.
            ax.text(0.98, 0.95 - 0.08 * line,
                    f"mean error {np.mean(values):.2f} $\\mathrm{{\\AA}}$, entropy {shannon_entropy(values):.2f}",
                    color=colour, fontsize=8, ha="right", va="top", transform=ax.transAxes)
        ax.set_xlim(0, x[-1])
        ax.set_ylim(0, None)
        ax.set_title(name, fontsize=10)
        ax.set_title("abcdef"[number], loc="left", fontweight="bold", fontsize=11)
        ax.set_xlabel("Average Minimum Distance ($\\mathrm{\\AA}$)")
        if number % 3 == 0:
            ax.set_ylabel("probability")
        ax.spines[["top", "right"]].set_visible(False)
    fig.legend(loc="upper center", ncol=2, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(HERE / "preview_histograms.png", dpi=130)
    fig.savefig(HERE.parents[1] / "paper" / "figures" / "fig_candidate_histograms.pdf")
    print("wrote", HERE / "preview_histograms.png")


if __name__ == "__main__":
    main()
