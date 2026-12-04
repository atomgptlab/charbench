"""Figure 2: one example signal and the whole dataset, for every modality.

Reads   ../../datasets/crystal_pattern_pairs/<modality>.json   the eight dataset files
        (built by datasets/crystal_pattern_pairs/make_crystal_pattern_pairs.py)
Writes  figure_2_data.json                         the numbers behind every panel
        figure_2_data_overview.pdf and .png        the figure
        ../../paper/figures/fig_data_overview.pdf  the copy that main.tex includes

Top row     one example signal per modality.
Bottom row  the whole dataset: a heat map for the binned signals (IR, Raman, INS, UV-Vis, eDOS, XRD),
            a histogram of all line frequencies for NQR, and the mean image for STEM.

Run:    conda activate atomgpt && python make_figure_2.py
"""
import base64
import io
import json
import re
import shutil
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
DATASETS = HERE.parent.parent / "datasets" / "crystal_pattern_pairs"
PAPER_COPY = HERE.parent.parent / "paper" / "figures" / "fig_data_overview.pdf"

# One column per modality, in the order of the dataset table in the paper.
MODALITIES = [
    ("nqr", "NQR"),
    ("ir", "IR"),
    ("raman", "Raman"),
    ("ins", "INS"),
    ("uvvis", "UV-Vis"),
    ("edos", "eDOS"),
    ("xrd", "XRD"),
    ("stem", "STEM"),
]

# The modalities whose signal is a list of numbers on a fixed x-axis.
BINNED = ["ir", "raman", "ins", "uvvis", "edos", "xrd"]

# How the figure writes the x-axis unit that a dataset file names in metadata.pattern.x_unit.
UNIT_LABELS = {"cm^-1": "cm$^{-1}$", "eV": "eV", "degrees 2-theta": r"2$\theta$ (deg)"}

# The heat map of a binned dataset splits the intensity axis (0 to 1) into this many levels.
INTENSITY_LEVELS = 60

# The NQR histogram has this many bins, evenly spaced on a logarithmic frequency axis.
NQR_BINS = 50


def load(modality):
    """Return the metadata and the records of one dataset file."""
    dataset = json.loads((DATASETS / f"{modality}.json").read_text())
    return dataset["metadata"], dataset["records"]


def count_intensities(signals):
    """For every bin of the x-axis, count the materials at each intensity level."""
    edges = np.linspace(0, 1, INTENSITY_LEVELS + 1)
    counts = np.zeros((INTENSITY_LEVELS, signals.shape[1]), dtype=int)
    for x_bin in range(signals.shape[1]):
        counts[:, x_bin], _ = np.histogram(signals[:, x_bin], bins=edges)
    return counts


def binned_panels(modality):
    """Example signal and heat-map numbers of a modality whose signal is binned."""
    metadata, records = load(modality)
    records = [record for record in records if record["pattern"] is not None]
    x_range = [metadata["pattern"]["x_min"], metadata["pattern"]["x_max"]]

    # Every signal is clipped at 0 (UV-Vis has small negative values) and scaled to a largest value of 1.
    signals = np.clip(np.array([record["pattern"] for record in records], dtype=float), 0, None)
    largest = signals.max(axis=1, keepdims=True)
    largest[largest == 0] = 1  # a signal that is zero everywhere stays zero
    signals = signals / largest

    # The example is the first signal with at least 3 bins above 5% of its maximum.
    bins_above = (signals > 0.05).sum(axis=1)
    example = int(np.argmax(bins_above >= 3))

    return {
        "example": {
            "id": records[example]["id"],
            "x_range": x_range,
            "intensity": np.round(signals[example], 4).tolist(),
        },
        "dataset": {
            "n_materials": len(records),
            "x_range": x_range,
            "x_unit": metadata["pattern"]["x_unit"],
            "counts": count_intensities(signals).tolist(),
            "mean_signal": np.round(signals.mean(axis=0), 4).tolist(),
        },
    }


def nqr_panels():
    """Example NQR line list, and the histogram of the line frequencies of the whole dataset."""
    _, records = load("nqr")

    # The example is the first test material with at least 3 lines.
    for record in records:
        if record["split"] == "test" and len(record["pattern"]) >= 3:
            lines = [[round(line["frequency_MHz"], 1), line["element"]] for line in record["pattern"]]
            example = {"id": record["id"], "lines": lines}
            break

    frequencies = np.array([line["frequency_MHz"] for record in records for line in record["pattern"]])
    edges = np.logspace(np.log10(frequencies.min()), np.log10(frequencies.max()), NQR_BINS + 1)
    counts, _ = np.histogram(frequencies, bins=edges)

    return {
        "example": example,
        "dataset": {
            "n_materials": len(records),
            "n_lines": len(frequencies),
            "bin_edges_MHz": [float(f"{edge:.4g}") for edge in edges],
            "counts": counts.tolist(),
        },
    }


def stem_panels():
    """Example STEM image, and the mean of all STEM images."""
    _, records = load("stem")
    example = None
    total = np.zeros((256, 256))
    for record in records:
        # The image is stored as a PNG file written as base64 text.
        image = np.asarray(Image.open(io.BytesIO(base64.b64decode(record["pattern"]))))
        assert image.shape == (256, 256), f"{record['id']} has shape {image.shape}"
        if example is None:  # the example is the first image
            example = {"id": record["id"], "image": image.tolist()}
        total += image / 255  # pixel values run from 0 to 255
    mean_image = total / len(records)

    return {
        "example": example,
        "dataset": {
            "n_images": len(records),
            "min": round(float(mean_image.min()), 4),
            "max": round(float(mean_image.max()), 4),
            "mean_image": np.round(mean_image, 4).tolist(),
        },
    }


def collect_panels():
    """Return, for every modality, the numbers of its example panel and of its whole-dataset panel."""
    panels = {modality: binned_panels(modality) for modality in BINNED}
    panels["nqr"] = nqr_panels()
    panels["stem"] = stem_panels()
    return panels


def save_data(panels):
    data = {
        "_meta": {
            "generated": str(date.today()),
            "made_by": "results/figure_2_data_overview/make_figure_2.py",
            "read_from": "datasets/crystal_pattern_pairs/<modality>.json, all records of every file",
            "binned_signals": "ir, raman, ins, uvvis, edos and xrd: every signal is clipped at 0 and divided by its largest value",
            "binned_example": "first signal with at least 3 bins above 0.05",
            "binned_counts": f"counts has {INTENSITY_LEVELS} rows, one per intensity level from 0 to 1, "
            "and one column per bin of the x-axis; each entry is a number of materials; "
            "the figure colours log10 of counts + 1",
            "nqr_example": "first test material with at least 3 lines; each line is frequency in MHz, element",
            "nqr_dataset": f"histogram of the frequencies of all lines, {NQR_BINS} bins evenly spaced in log10 of the frequency",
            "stem_example": "first image of the file; pixel values 0 to 255",
            "stem_mean_image": "mean over all images of pixel value / 255; "
            "the figure's colour scale runs from min to max",
        },
        "panels": panels,
    }
    text = json.dumps(data, indent=1)

    # Put every innermost list on one line, so a matrix takes one line per row.
    def on_one_line(match):
        return "[" + " ".join(match.group(1).split()) + "]"

    text = re.sub(r"\[\s+([^\[\]{}]*?)\s+\]", on_one_line, text)
    (HERE / "figure_2_data.json").write_text(text + "\n")


def draw_example(ax, modality, example):
    if modality == "nqr":
        frequencies = [frequency for frequency, _ in example["lines"]]
        for number, (frequency, element) in enumerate(example["lines"]):
            ax.vlines(frequency, 0, 1, color="0.15", linewidth=0.8)
            # Every second element label sits higher, so that close lines do not overlap.
            label_height = 1.04 + 0.22 * (number % 2)
            ax.text(frequency, label_height, element, ha="center", va="bottom", fontsize=5)
        pad = 0.2 * (max(frequencies) - min(frequencies))
        ax.set_xlim(min(frequencies) - pad, max(frequencies) + pad)
        ax.set_ylim(0, 1.6)
        ax.set_yticks([])
        ax.set_xlabel("MHz")
    elif modality == "stem":
        ax.imshow(example["image"], cmap="gray", vmin=0, vmax=255)
        ax.set_xticks([])
        ax.set_yticks([])
    else:  # a binned signal
        x_first, x_last = example["x_range"]
        intensity = np.array(example["intensity"])
        x = np.linspace(x_first, x_last, len(intensity))
        if modality == "xrd":  # a simulated pattern is a set of sharp peaks, drawn as sticks
            peaks = intensity > 0
            ax.vlines(x[peaks], 0, intensity[peaks], color="0.15", linewidth=0.6)
        else:
            ax.plot(x, intensity, color="0.15", linewidth=0.6)
            ax.fill_between(x, intensity, color="0.15", alpha=0.15, linewidth=0)
        ax.set_xlim(x_first, x_last)
        ax.set_ylim(0, 1.05)
        ax.set_yticks([])
        ax.tick_params(labelbottom=False)  # same x-axis as the heat map below


def draw_dataset(ax, modality, dataset):
    if modality == "nqr":
        ax.stairs(dataset["counts"], dataset["bin_edges_MHz"], fill=True, color="0.15")
        ax.set_xscale("log")
        ax.set_xlim(dataset["bin_edges_MHz"][0], dataset["bin_edges_MHz"][-1])
        ax.set_xticks([1e-2, 1e0, 1e2, 1e4])
        ax.minorticks_off()
        ax.set_yticks([])
        ax.set_xlabel("MHz")
    elif modality == "stem":
        ax.imshow(dataset["mean_image"], cmap="magma", vmin=dataset["min"], vmax=dataset["max"])
        ax.set_xticks([])
        ax.set_yticks([])
    else:  # a binned dataset
        x_first, x_last = dataset["x_range"]
        mean_signal = dataset["mean_signal"]
        ax.imshow(
            np.log10(np.array(dataset["counts"]) + 1),
            origin="lower",
            aspect="auto",
            extent=[x_first, x_last, 0, 1],
            cmap="magma",
        )
        ax.plot(np.linspace(x_first, x_last, len(mean_signal)), mean_signal, color="#7fe0d0", linewidth=0.6)
        ax.set_yticks([])
        ax.set_xlabel(UNIT_LABELS[dataset["x_unit"]])


def plot(panels):
    plt.rcParams.update({"font.size": 6, "axes.titlesize": 7, "pdf.fonttype": 42})
    # Two rows, one column per modality, as wide as the page text (6.5 in).
    fig, axes = plt.subplots(2, len(MODALITIES), figsize=(6.5, 2.0))

    for column, (modality, title) in enumerate(MODALITIES):
        axes[0, column].set_title(title)
        draw_example(axes[0, column], modality, panels[modality]["example"])
        draw_dataset(axes[1, column], modality, panels[modality]["dataset"])
    for ax in axes.ravel():
        ax.tick_params(length=2, labelsize=5)

    axes[0, 0].set_ylabel("Example")
    axes[1, 0].set_ylabel("Whole dataset")

    fig.tight_layout(w_pad=0.8, h_pad=0.4)
    fig.savefig(HERE / "figure_2_data_overview.pdf")
    fig.savefig(HERE / "figure_2_data_overview.png", dpi=300)
    shutil.copyfile(HERE / "figure_2_data_overview.pdf", PAPER_COPY)


if __name__ == "__main__":
    panels = collect_panels()
    save_data(panels)
    plot(panels)
    for modality, _ in MODALITIES:
        dataset = panels[modality]["dataset"]
        size = dataset.get("n_materials", dataset.get("n_images"))
        print(f"{modality:6s} example {panels[modality]['example']['id']}, whole dataset {size}")
    print(f"written to {HERE} and {PAPER_COPY}")
