"""Figure 2: one example signal and the whole dataset, for every modality.

Reads   ../../datasets/crystal_pattern_pairs/<modality>.json   the eight dataset files
        (built by datasets/crystal_pattern_pairs/make_crystal_pattern_pairs.py)
Writes  figure_2_data.json                         the numbers behind every panel
        figure_2_data_overview.pdf and .png        the figure
        ../../paper/paper/figures/fig_data_overview.pdf  the copy that main.tex includes

Top row     (panels A to H) the crystal structure of the example material of the middle row. The
            drawings are made by draw_example_structures.py (vector shapes, another Python environment),
            which reads figure_2_data.json. So the order is: this script, that script, this script.
Middle row  (panels I to P) one example signal per modality.
Bottom row  (panels Q to X) the whole dataset: a heat map of all signals for NQR, IR, Raman, INS,
            UV-Vis, eDOS and XRD, and the mean image for STEM.

The NQR dataset stores only line frequencies, no intensities. Every NQR line is therefore drawn
as a Lorentzian of the same height, and the signal of a material is the sum of its Lorentzians.

Run:    conda activate atomgpt && python make_figure_2.py
"""
import base64
import io
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "crystal_drawings"))
from draw_shapes import draw_element_badges, draw_shapes  # noqa: E402

HERE = Path(__file__).resolve().parent
DATASETS = HERE.parent.parent / "datasets" / "crystal_pattern_pairs"
PAPER_COPY = HERE.parent.parent / "paper" / "paper" / "figures" / "fig_data_overview.pdf"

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
UNIT_LABELS = {"cm^-1": "cm$^{-1}$", "eV": "eV", "degrees 2-theta": "2$\\theta$ (\u00b0)"}

# The heat map of a binned dataset splits the intensity axis (0 to 1) into this many levels.
INTENSITY_LEVELS = 60

# The NQR signal of a material is a sum of Lorentzians, one per line, all of the same height.
# The NQR frequencies span seven powers of ten, so the x-axis is log10 of the frequency in MHz.
# Every Lorentzian has this half width at half maximum on that axis (0.02 is 4.7% of the frequency).
# The width is chosen so that the lines can be seen; it is not a measured line width.
NQR_HALF_WIDTH = 0.02
# The whole-dataset panel computes every NQR signal at this many points, evenly spaced on that axis.
NQR_POINTS = 700
# The example panel shows the frequencies from the lowest line / this to the highest line * this.
NQR_EXAMPLE_MARGIN = 1.6

# The XRD example is also drawn as a sum of Lorentzians, one per peak, with the height of the peak.
# Every Lorentzian has this half width at half maximum, in degrees 2-theta. The width is chosen so
# that the peaks can be seen in a small panel; it is not the width of a measured peak.
XRD_HALF_WIDTH = 0.5
XRD_POINTS = 2000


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


def sum_of_lorentzians(line_frequencies, x_frequencies):
    """Return the NQR signal at x_frequencies (MHz): one Lorentzian of height 1 per line, added up.

    The Lorentzians are taken on the axis log10(frequency), with half width NQR_HALF_WIDTH.
    The sum is divided by its largest value, like every other signal of the figure.
    """
    x = np.log10(np.asarray(x_frequencies, dtype=float))
    total = np.zeros(len(x))
    for frequency in line_frequencies:
        distance = (x - np.log10(frequency)) / NQR_HALF_WIDTH
        total += 1 / (1 + distance**2)
    return total / total.max()


def nqr_panels():
    """Example NQR signal and heat-map numbers; every signal is a sum of Lorentzians."""
    _, records = load("nqr")

    # The example is the first test material with at least 3 lines.
    for record in records:
        if record["split"] == "test" and len(record["pattern"]) >= 3:
            lines = [[round(line["frequency_MHz"], 1), line["element"]] for line in record["pattern"]]
            frequencies = [frequency for frequency, _ in lines]
            x_range = [min(frequencies) / NQR_EXAMPLE_MARGIN, max(frequencies) * NQR_EXAMPLE_MARGIN]
            x = np.logspace(np.log10(x_range[0]), np.log10(x_range[1]), NQR_POINTS)
            example = {
                "id": record["id"],
                "lines": lines,
                "x_range_MHz": [round(limit, 2) for limit in x_range],
                "intensity": np.round(sum_of_lorentzians(frequencies, x), 4).tolist(),
            }
            break

    # The whole dataset: the signal of every material on one frequency axis, from the lowest
    # to the highest line of the dataset.
    all_frequencies = [line["frequency_MHz"] for record in records for line in record["pattern"]]
    x_range = [min(all_frequencies), max(all_frequencies)]
    x = np.logspace(np.log10(x_range[0]), np.log10(x_range[1]), NQR_POINTS)
    signals = np.array(
        [sum_of_lorentzians([line["frequency_MHz"] for line in record["pattern"]], x) for record in records]
    )

    return {
        "example": example,
        "dataset": {
            "n_materials": len(records),
            "n_lines": len(all_frequencies),
            "x_range_MHz": x_range,
            "counts": count_intensities(signals).tolist(),
            "mean_signal": np.round(signals.mean(axis=0), 4).tolist(),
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
            "xrd_example": "the figure draws the stored XRD example as a sum of Lorentzians, one per bin above 0, "
            f"with the height of the bin and half width at half maximum {XRD_HALF_WIDTH} degrees 2-theta, divided by "
            "its largest value; the width is chosen for display and is not the width of a measured peak",
            "nqr_signal": "the dataset stores line frequencies without intensities; the signal of a material is "
            "the sum of one Lorentzian of height 1 per line, taken on the axis log10(frequency in MHz) with "
            f"half width at half maximum {NQR_HALF_WIDTH}, and divided by its largest value; "
            "the width is chosen for display and is not a measured line width",
            "nqr_example": "first test material with at least 3 lines; each line is frequency in MHz, element; "
            f"intensity is the signal at {NQR_POINTS} points evenly spaced in log10 of the frequency over x_range_MHz",
            "nqr_dataset": f"the signal of every material at {NQR_POINTS} points evenly spaced in log10 of the "
            "frequency over x_range_MHz; counts and mean_signal are as for the binned signals",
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
        x_first, x_last = example["x_range_MHz"]
        intensity = np.array(example["intensity"])
        x = np.logspace(np.log10(x_first), np.log10(x_last), len(intensity))
        ax.plot(x, intensity, color="0.15", linewidth=0.6)
        ax.fill_between(x, intensity, color="0.15", alpha=0.15, linewidth=0)
        for number, (frequency, element) in enumerate(example["lines"]):
            # Every second element label sits higher, so that close lines do not overlap.
            label_height = 1.04 + 0.22 * (number % 2)
            ax.text(frequency, label_height, element, ha="center", va="bottom", fontsize=5)
        ax.set_xscale("log")
        ax.set_xlim(x_first, x_last)
        # Plain numbers at 1, 2 and 5 times every power of ten that falls inside the panel.
        ticks = [m * 10.0**p for p in range(-2, 5) for m in (1, 2, 5) if x_first < m * 10.0**p < x_last]
        ax.set_xticks(ticks)
        ax.set_xticklabels([f"{tick:g}" for tick in ticks])
        ax.minorticks_off()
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
        if modality == "xrd":  # a simulated pattern is a set of sharp peaks: one Lorentzian per peak
            peaks = intensity > 0
            fine_x = np.linspace(x_first, x_last, XRD_POINTS)
            distance = (fine_x[:, None] - x[peaks]) / XRD_HALF_WIDTH
            x, intensity = fine_x, (intensity[peaks] / (1 + distance**2)).sum(axis=1)
            intensity = intensity / intensity.max()
        ax.plot(x, intensity, color="0.15", linewidth=0.6)
        ax.fill_between(x, intensity, color="0.15", alpha=0.15, linewidth=0)
        ax.set_xlim(x_first, x_last)
        ax.set_ylim(0, 1.05)
        ax.set_yticks([])
        ax.tick_params(labelbottom=False)  # same x-axis as the whole dataset below


def draw_dataset(ax, modality, dataset, unit_label):
    if modality == "nqr":
        # The same heat map as for a binned dataset, on the axis log10(frequency).
        x_first, x_last = np.log10(dataset["x_range_MHz"])
        mean_signal = dataset["mean_signal"]
        ax.imshow(
            np.log10(np.array(dataset["counts"]) + 1),
            origin="lower",
            aspect="auto",
            extent=[x_first, x_last, 0, 1],
            cmap="magma",
        )
        # The mean signal is far below 1, because a material has few lines. It is drawn divided
        # by its largest value, so that its shape can be seen.
        mean_signal = np.array(mean_signal) / max(mean_signal)
        ax.plot(np.linspace(x_first, x_last, len(mean_signal)), mean_signal, color="#7fe0d0", linewidth=0.6)
        ax.set_xticks([-2, 0, 2, 4])
        ax.set_xticklabels(["$10^{-2}$", "$10^{0}$", "$10^{2}$", "$10^{4}$"])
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
        ax.set_xlabel(unit_label)


def draw_structure(ax, modality, structures):
    """The drawing of the example material, its formula above it and its elements below it."""
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])
    drawing_file = HERE / "example_structures" / f"{modality}.json"
    if modality not in structures or not drawing_file.exists():
        return
    # The drawing is made of vector shapes and is centred in a square, so that all structure panels have the same size.
    draw_shapes(ax, json.loads(drawing_file.read_text()), outline_width=0.25)
    ax.set_anchor("N")      # the square stands at the top of its place in the grid, so the layout sees where its titles are
    formula = re.sub(r"(\d+)", r"$_{\1}$", structures[modality]["formula"])       # BPO4 -> BPO$_4$
    ax.set_title(formula, loc="right", fontsize=5.5, pad=2)
    elements = structures[modality]["elements"]
    # Up to three elements stand on one line below the drawing; four elements stand on two lines.
    draw_element_badges(ax, elements, y=-0.09, fontsize=4.6, step=0.19, per_line=3 if len(elements) <= 3 else 2,
                        line_height=0.1)


def plot(panels):
    plt.rcParams.update({"font.size": 6, "axes.titlesize": 7, "pdf.fonttype": 42})
    # Three rows, one column per modality, as wide as the page text (6.5 in). At this height the panels are square.
    # The element names below the top row stand in the gap between the top row and the middle row.
    fig, axes = plt.subplots(3, len(MODALITIES), figsize=(6.5, 3.3))
    structures_file = HERE / "example_structures.json"
    structures = json.loads(structures_file.read_text()) if structures_file.exists() else {}

    for column, (modality, title) in enumerate(MODALITIES):
        dataset = panels[modality]["dataset"]
        # The drawing belongs to the example only if it was made for the same material.
        if structures.get(modality, {}).get("id") == panels[modality]["example"]["id"]:
            draw_structure(axes[0, column], modality, structures)
        else:
            print(f"no drawing of the {modality} example: run draw_example_structures.py and then this script again")
            draw_structure(axes[0, column], modality, {})
        draw_example(axes[1, column], modality, panels[modality]["example"])
        draw_dataset(axes[2, column], modality, dataset, UNIT_LABELS.get(dataset.get("x_unit")))
        # The name of the modality stands one line above the letter and the formula of the top panel.
        axes[0, column].annotate(title, xy=(0.5, 1), xycoords="axes fraction", xytext=(0, 11),
                                 textcoords="offset points", ha="center", va="bottom", fontsize=7)
    # A bold letter above the upper left corner of every panel: a to h, i to p, q to x.
    for ax, letter in zip(axes.ravel(), "ABCDEFGHIJKLMNOPQRSTUVWX"):
        ax.set_title(letter, loc="left", fontweight="bold", fontsize=7, pad=2)
    for ax in axes.ravel():
        ax.tick_params(length=2, labelsize=5)

    axes[0, 0].set_ylabel("Example material")
    axes[1, 0].set_ylabel("Experimental\ninput")
    axes[2, 0].set_ylabel("Whole dataset")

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
