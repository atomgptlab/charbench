"""Figure 2: one example signal and one whole-dataset heat map for every modality.

Reads   the four full-spectrum files listed in SPECTRA      IR, Raman, INS, UV-Vis
        ../../datasets/hugging_face_source/nqrgpt_dft_nosg             NQR prompts
        ../../datasets/hugging_face_source/microscopygpt_jarvisdft_2d  STEM images
Writes  figure_2_data.json                         the numbers behind every panel
        figure_2_data_overview.pdf and .png        the figure
        ../../paper/figures/fig_data_overview.pdf  the copy that main.tex includes

A panel with nothing to plot yet is drawn as an empty box that says "No data".

Run:    conda activate atomgpt && python make_figure_2.py
"""
import json
import re
import shutil
from datetime import date
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from datasets import load_from_disk

HERE = Path(__file__).resolve().parent
HUGGING_FACE = HERE.parent.parent / "datasets" / "hugging_face_source"
PAPER_COPY = HERE.parent.parent / "paper" / "figures" / "fig_data_overview.pdf"

# One column per modality, in the order of the dataset table in the paper.
MODALITIES = [
    ("nqr", "NQR"),
    ("ir", "IR"),
    ("raman", "Raman"),
    ("ins", "INS"),
    ("uvvis", "UV-Vis"),
    ("xrd", "XRD"),
    ("stem", "STEM"),
]

# Full-spectrum files: a list with one record per material, {jid, atoms, <spectrum>}.
# modality: (file, name of the spectrum field, first x value, last x value, unit of the x-axis)
SPECTRA = {
    "ir": ("/data/kchoudh2/extra_smooth/prebuilt/ir_id_prop.json", "target", 0, 2000, "cm$^{-1}$"),
    "raman": ("/data/kchoudh2/extra_smooth/prebuilt/raman_id_prop.json", "target", 50, 1000, "cm$^{-1}$"),
    "ins": ("/data/kchoudh2/work/alignn2026/datasets_build/ins_elasticdb.json", "ins_dos", 0, 1000, "cm$^{-1}$"),
    "uvvis": ("/data/kchoudh2/extra_smooth/prebuilt/diel_id_prop.json", "target", 0, 15, "eV"),
}
NQR_DATASET = HUGGING_FACE / "nqrgpt_dft_nosg"
STEM_DATASET = HUGGING_FACE / "microscopygpt_jarvisdft_2d"

# The heat map of a spectral dataset splits the intensity axis (0 to 1) into this many levels.
INTENSITY_LEVELS = 60


def load_spectra(path, field):
    """Return the material ids and their spectra, each spectrum scaled so its largest value is 1."""
    records = json.loads(Path(path).read_text())
    ids = [record["jid"] for record in records]
    spectra = np.array([record[field] for record in records], dtype=float)
    spectra = np.clip(spectra, 0, None)  # UV-Vis has some small negative values
    largest = spectra.max(axis=1, keepdims=True)
    largest[largest == 0] = 1  # a spectrum that is zero everywhere stays zero
    return ids, spectra / largest


def count_intensities(spectra):
    """For every spectral bin, count the materials at each intensity level."""
    edges = np.linspace(0, 1, INTENSITY_LEVELS + 1)
    counts = np.zeros((INTENSITY_LEVELS, spectra.shape[1]), dtype=int)
    for spectral_bin in range(spectra.shape[1]):
        counts[:, spectral_bin], _ = np.histogram(spectra[:, spectral_bin], bins=edges)
    return counts


def spectrum_panels(modality):
    """Example spectrum and heat-map numbers of one spectral modality."""
    path, field, x_first, x_last, _ = SPECTRA[modality]
    ids, spectra = load_spectra(path, field)

    # The example is the first spectrum with at least 3 bins above 5% of its maximum.
    bins_above = (spectra > 0.05).sum(axis=1)
    example = int(np.argmax(bins_above >= 3))

    return {
        "example": {
            "id": ids[example],
            "x_range": [x_first, x_last],
            "intensity": np.round(spectra[example], 4).tolist(),
        },
        "heat_map": {
            "n_materials": len(ids),
            "x_range": [x_first, x_last],
            "counts": count_intensities(spectra).tolist(),
            "mean_spectrum": np.round(spectra.mean(axis=0), 4).tolist(),
        },
    }


def nqr_panels():
    """Example NQR line list. NQR has no binned spectrum, so it has no heat map yet."""
    for row in load_from_disk(str(NQR_DATASET))["test"]:
        lines = re.findall(r"([\d.]+) MHz \(([A-Za-z]+)\)", row["input"])
        if len(lines) >= 3:  # the example is the first test prompt with at least 3 lines
            example = {
                "id": row["id"],
                "lines": [[float(frequency), element] for frequency, element in lines],
            }
            return {"example": example, "heat_map": None}


def stem_panels():
    """Example STEM image, and the mean of all STEM images as the heat map."""
    dataset = load_from_disk(str(STEM_DATASET))
    example = None
    total = np.zeros((256, 256))
    n_images = 0
    for split in ["train", "test"]:
        for row in dataset[split]:
            image = np.asarray(row["image"])
            assert image.shape == (256, 256), f"{row['id']} has shape {image.shape}"
            if example is None:  # the example is the first image
                example = {"id": row["id"], "image": image.tolist()}
            total += image / 255  # pixel values run from 0 to 255
            n_images += 1
    mean_image = total / n_images

    return {
        "example": example,
        "heat_map": {
            "n_images": n_images,
            "min": round(float(mean_image.min()), 4),
            "max": round(float(mean_image.max()), 4),
            "mean_image": np.round(mean_image, 4).tolist(),
        },
    }


def collect_panels():
    """Return, for every modality, the numbers of its example panel and its heat-map panel."""
    panels = {modality: spectrum_panels(modality) for modality in SPECTRA}
    panels["nqr"] = nqr_panels()
    panels["xrd"] = {"example": None, "heat_map": None}  # no full XRD pattern is stored anywhere
    panels["stem"] = stem_panels()
    return panels


def save_data(panels):
    data = {
        "_meta": {
            "generated": str(date.today()),
            "made_by": "results/figure_2_data_overview/make_figure_2.py",
            "read_from": {
                **{modality: path for modality, (path, *_) in SPECTRA.items()},
                "nqr": "datasets/hugging_face_source/nqrgpt_dft_nosg, test split",
                "stem": "datasets/hugging_face_source/microscopygpt_jarvisdft_2d, train and test splits",
            },
            "null": "a panel that is null has no data and is drawn as an empty box that says No data",
            "spectra": "every spectrum is clipped at 0 and divided by its largest value",
            "spectrum_example": "first spectrum with at least 3 bins above 0.05",
            "spectrum_counts": f"counts has {INTENSITY_LEVELS} rows, one per intensity level from 0 to 1, "
            "and one column per spectral bin; each entry is a number of materials; "
            "the figure colours log10 of counts + 1",
            "nqr_example": "first test prompt with at least 3 lines; each line is frequency in MHz, element",
            "stem_example": "first image of the train split; pixel values 0 to 255",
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


def draw_no_data(ax):
    ax.text(0.5, 0.5, "No data", transform=ax.transAxes, ha="center", va="center", color="0.5")
    ax.set_xticks([])
    ax.set_yticks([])


def draw_example(ax, modality, example):
    if example is None:
        draw_no_data(ax)
    elif modality == "nqr":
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
    else:  # a spectrum
        x_first, x_last = example["x_range"]
        intensity = example["intensity"]
        x = np.linspace(x_first, x_last, len(intensity))
        ax.plot(x, intensity, color="0.15", linewidth=0.6)
        ax.fill_between(x, intensity, color="0.15", alpha=0.15, linewidth=0)
        ax.set_xlim(x_first, x_last)
        ax.set_ylim(0, 1.05)
        ax.set_yticks([])
        ax.tick_params(labelbottom=False)  # same x-axis as the heat map below


def draw_heat_map(ax, modality, heat_map):
    if heat_map is None:
        draw_no_data(ax)
    elif modality == "stem":
        ax.imshow(heat_map["mean_image"], cmap="magma", vmin=heat_map["min"], vmax=heat_map["max"])
        ax.set_xticks([])
        ax.set_yticks([])
    else:  # a spectral dataset
        x_first, x_last = heat_map["x_range"]
        mean_spectrum = heat_map["mean_spectrum"]
        ax.imshow(
            np.log10(np.array(heat_map["counts"]) + 1),
            origin="lower",
            aspect="auto",
            extent=[x_first, x_last, 0, 1],
            cmap="magma",
        )
        ax.plot(np.linspace(x_first, x_last, len(mean_spectrum)), mean_spectrum, color="#7fe0d0", linewidth=0.6)
        ax.set_yticks([])
        ax.set_xlabel(SPECTRA[modality][4])


def plot(panels):
    plt.rcParams.update({"font.size": 6, "axes.titlesize": 7, "pdf.fonttype": 42})
    # Two rows of seven panels, as wide as the page text (6.5 in).
    fig, axes = plt.subplots(2, 7, figsize=(6.5, 2.0))

    for column, (modality, title) in enumerate(MODALITIES):
        axes[0, column].set_title(title)
        draw_example(axes[0, column], modality, panels[modality]["example"])
        draw_heat_map(axes[1, column], modality, panels[modality]["heat_map"])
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
        drawn = [name for name in ["example", "heat_map"] if panels[modality][name] is not None]
        print(f"{modality:6s} drawn: {', '.join(drawn) or 'nothing (No data)'}")
    print(f"written to {HERE} and {PAPER_COPY}")
