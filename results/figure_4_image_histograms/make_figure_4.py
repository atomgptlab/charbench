"""Step 2 of Figure 4: the error histograms of sampled predictions without and with the image.

    /data/ccamp104/envs/crystal-drawings/bin/python draw_structures.py                      # step 1
    /home/ccamp104/conda/miniconda3/envs/atomgpt/bin/python make_figure_4.py              # step 2

Twelve panels, one column per material (two STEM materials, then two XRD materials) and three rows:
    A to D   the error histograms of 100 sampled predictions of two instances of Qwen3-VL-8B:
             one fine-tuned with the stoichiometry alone, one fine-tuned with the stoichiometry and the image
    E to H   the experimental input, drawn for display: a simulated STEM image without noise on a fine grid,
             or the simulated XRD pattern as a sum of Lorentzians. The model itself receives an image of
             256 x 256 pixels (a noisy STEM image, or a small line plot of the XRD pattern). At the
             left side of a STEM image stand the Miller indices of the plane that the image shows.
    I to L   the material, which is the true crystal structure, as vector graphics (the shapes come
             from draw_structures.py)

The histograms follow the rules of DECISIONS.md (decisions 87 and 90 to 92). Every sampled structure
adds one Gaussian at its error with a standard deviation of 0.1 angstrom, the bin width of the
histograms; the part below zero is folded back. The curve is normalized like the histogram of the
manuscript: its height is the probability that an error falls into a bin of 0.1 angstrom at that
place. Each histogram carries its mean error (the mean of the errors) and its Shannon entropy
H = -sum_i (n_i / R) ln(n_i / R) over bins of 0.1 angstrom, with R = 100 sampled structures.

Reads   structures.json                                        from draw_structures.py
        ../experiment_2_images/errors.csv                      the error of every sampled structure
        ../../datasets/experiment_3/xrd/text/formula_signal    the peaks of the XRD pattern given to the model
Writes  figure_4_image_histograms.pdf and .png, figure_4_data.json
        ../../paper/paper/figures/fig_image_histograms.pdf           the copy that main.tex includes
"""
import csv
import io
import json
import re
import shutil
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator
import numpy as np
from datasets import load_from_disk

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "crystal_drawings"))
from draw_shapes import draw_element_badges, draw_shapes  # noqa: E402
PAPER_COPY = REPO / "paper" / "paper" / "figures" / "fig_image_histograms.pdf"

BIN_WIDTH = 0.1  # angstrom; also the standard deviation of the Gaussian of one sampled structure
RUNS = {"without_image": ("#4477aa", "Stoichiometry"), "with_image": ("#ee6677", "Stoichiometry and image")}
MODALITY_NAMES = {"stem": "STEM", "xrd": "XRD"}
IMAGE_TITLES = {"stem": "Simulated STEM image", "xrd": "Simulated XRD pattern"}

# The STEM image of the figure is simulated like the images of the dataset (AtomVision): every atom adds
# a Gaussian whose height is its atomic number to the power 1.7. Here there is no noise and the grid is fine.
STEM_FIELD = 20.0          # side of the square image, angstrom
STEM_PIXELS = 800          # pixels per side
STEM_POWER = 1.7           # brightness of an atom = atomic number to this power
STEM_WIDTH = 0.5           # standard deviation of the Gaussian of an atom, angstrom
# Every XRD peak is drawn as a Lorentzian with this half width at half maximum (degrees 2-theta), as in Figure 2.
XRD_HALF_WIDTH = 0.5

# The layout, in inches: the size of the figure, the left edge of the four columns, the width of a panel, and the
# bottom edge and the height of the three rows (histograms, images, structures). The images and the structures
# are square. The rows stand as close together as the titles and the axis labels between them allow.
WIDTH, HEIGHT = 6.5, 5.0
COLUMN_LEFTS = [0.45, 1.99, 3.53, 5.07]
PANEL_WIDTH = 1.20
ROW_BOTTOMS = [3.64, 1.92, 0.22]
ROW_HEIGHTS = [1.00, 1.20, 1.20]
ANGSTROM = r"$\mathrm{\AA}$"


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


def read_errors():
    """(id, run) -> list of the errors of the sampled structures that could be scored."""
    errors = {}
    with (HERE.parent / "experiment_2_images" / "errors.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            if row["amd_error"]:
                errors.setdefault((row["id"], row["run"]), []).append(float(row["amd_error"]))
    return errors


def read_poscar(poscar):
    """Elements, cell (3 x 3, angstrom) and fractional positions from the POSCAR text of structures.json."""
    lines = [line.split() for line in io.StringIO(poscar).read().strip().splitlines()]
    cell = np.array(lines[2:5], dtype=float) * float(lines[1][0])
    elements = [element for element, count in zip(lines[5], lines[6]) for _ in range(int(count))]
    positions = np.array([line[:3] for line in lines[8:8 + len(elements)]], dtype=float)
    return elements, cell, positions


def simulated_stem_image(poscar, atomic_numbers):
    """A STEM image of a layer seen along its vacuum axis: one Gaussian per atom, without noise."""
    elements, cell, positions = read_poscar(poscar)
    in_plane = cell[:2, :2]                                   # the two cell vectors of the layer (the third is vacuum)
    grid = np.linspace(-STEM_FIELD / 2, STEM_FIELD / 2, STEM_PIXELS)
    x, y = np.meshgrid(grid, grid)
    image = np.zeros_like(x)
    repeats = int(STEM_FIELD / np.abs(in_plane).max()) + 2      # enough copies of the cell to fill the image
    for element, position in zip(elements, positions):
        for i in range(-repeats, repeats + 1):
            for j in range(-repeats, repeats + 1):
                atom_x, atom_y = (position[0] + i) * in_plane[0] + (position[1] + j) * in_plane[1]
                if abs(atom_x) < STEM_FIELD / 2 + 3 * STEM_WIDTH and abs(atom_y) < STEM_FIELD / 2 + 3 * STEM_WIDTH:
                    image += atomic_numbers[element] ** STEM_POWER * np.exp(
                        -((x - atom_x) ** 2 + (y - atom_y) ** 2) / (2 * STEM_WIDTH**2))
    return image / image.max()


def draw_stem_image(ax, poscar, atomic_numbers, miller_indices):
    ax.imshow(simulated_stem_image(poscar, atomic_numbers), cmap="gray", vmin=0, vmax=1, interpolation="bilinear",
              extent=(0, STEM_FIELD, 0, STEM_FIELD))
    # A bar of 5 angstrom below the image shows the scale, where the label of a horizontal axis would stand.
    ax.plot([0, 5], [-1.2, -1.2], color="black", linewidth=1.2, solid_capstyle="butt", clip_on=False)
    ax.text(5.6, -1.2, f"5 {ANGSTROM}", color="black", ha="left", va="center", fontsize=6.5)
    # The Miller indices of the plane shown stand at the left of the image, where the label of a vertical axis would stand.
    ax.text(-1.2, STEM_FIELD / 2, f"Miller indices ({miller_indices})", color="black", ha="center", va="center",
            rotation=90, fontsize=6.5)
    ax.set_xlim(0, STEM_FIELD)
    ax.set_ylim(0, STEM_FIELD)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)


def draw_xrd_pattern(ax, material):
    """The simulated XRD pattern that the model was given, as a smooth curve: one Lorentzian per peak.

    The peaks (position and relative intensity) are read from the text prompt of the same material in
    the dataset of EXP2, which lists every peak of the pattern that the image of the model shows.
    """
    test = load_from_disk(str(REPO / "datasets" / "experiment_3" / "xrd" / "text" / "formula_signal"))["test"]
    prompt = test[test["id"].index(material)]["input"]
    peak_list = prompt.split("(intensity, tallest = 1):")[1].split("\n")[0]
    peaks = np.array(re.findall(r"([\d.]+) \(([\d.]+)\)", peak_list), dtype=float)      # rows of (2-theta, intensity)
    x = np.linspace(10, 90, 3000)
    distance = (x[:, None] - peaks[:, 0]) / XRD_HALF_WIDTH
    curve = (peaks[:, 1] / (1 + distance**2)).sum(axis=1)
    curve /= curve.max()
    ax.fill_between(x, curve, color="#7b6fd0", alpha=0.30, linewidth=0)
    ax.plot(x, curve, color="#4b3fa8", linewidth=0.8)
    ax.set_xlim(10, 90)
    ax.set_ylim(0, 1.08)
    ax.set_xlabel(r"2$\theta$ (degrees)")
    ax.set_yticks([])          # the intensity is relative, so the axis carries no numbers
    ax.spines[["top", "right", "left"]].set_visible(False)


def letter(ax, text, title):
    """Write the bold letter of a panel and, right after it, the title of the panel."""
    ax.set_title(rf"$\mathbf{{{text}}}$  {title}", loc="left", fontsize=7, pad=3)


def main():
    plt.rcParams.update({"font.size": 7, "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6})
    structures = json.loads((HERE / "structures.json").read_text())
    errors = read_errors()
    data = {"_meta": {"made_by": "results/figure_4_image_histograms/make_figure_4.py", "bin_width_angstrom": BIN_WIDTH,
                      "model": "Qwen3-VL-8B-Instruct", "mean_error": "mean of the errors, in angstrom",
                      "entropy": "Shannon entropy of the histogram with bins of 0.1 angstrom, natural logarithm"},
            "materials": {}}

    fig = plt.figure(figsize=(WIDTH, HEIGHT))
    letters = "ABCDEFGHIJKL"
    for column, structure in enumerate(structures):
        modality, material, name = structure["modality"], structure["id"], structure["name"]
        # add_axes takes fractions of the figure, so every length in inches is divided by the size of the figure.
        histogram_ax, image_ax, structure_ax = [
            fig.add_axes([COLUMN_LEFTS[column] / WIDTH, bottom / HEIGHT, PANEL_WIDTH / WIDTH, height / HEIGHT])
            for bottom, height in zip(ROW_BOTTOMS, ROW_HEIGHTS)]

        # First row: the two error histograms, each with its mean error and its entropy in its colour.
        largest = max(max(errors[material, run]) for run in RUNS)
        x = np.linspace(0, largest + 3 * BIN_WIDTH, 1500)
        data["materials"][material] = {"modality": modality}
        tallest = 0
        for line, (run, (colour, label)) in enumerate(RUNS.items()):
            values = errors[material, run]
            curve = continuous_histogram(values, x)
            mean_error, entropy = float(np.mean(values)), shannon_entropy(values)
            histogram_ax.fill_between(x, curve, color=colour, alpha=0.35, linewidth=0)
            histogram_ax.plot(x, curve, color=colour, linewidth=0.9)
            for x_text, text in [(0.50, f"{mean_error:.2f} {ANGSTROM}"), (0.87, f"{entropy:.2f}")]:
                histogram_ax.text(x_text, 0.88 - 0.10 * line, text, color=colour, ha="center", va="top",
                                  transform=histogram_ax.transAxes, fontsize=5.8)
            tallest = max(tallest, curve.max())
            data["materials"][material][run] = {"n_sampled_structures": len(values), "mean_error": mean_error,
                                               "entropy": entropy, "errors": [round(value, 4) for value in values]}
        for x_text, text in [(0.50, "Mean error"), (0.87, "Entropy")]:
            histogram_ax.text(x_text, 0.99, text, ha="center", va="top", transform=histogram_ax.transAxes, fontsize=5.8)
        histogram_ax.set_xlim(0, x[-1])
        histogram_ax.set_ylim(0, 1.6 * tallest)           # room for the numbers above the curves
        # The label of the x-axis stands under every histogram, on two lines because the panel is narrow.
        histogram_ax.set_xlabel(f"Average Minimum\nDistance ({ANGSTROM})", fontsize=6.5, labelpad=1.5, linespacing=1.0)
        histogram_ax.yaxis.set_major_locator(MaxNLocator(4))
        if column == 0:
            histogram_ax.set_ylabel("Probability")
        histogram_ax.tick_params(labelsize=6, length=2.5, pad=2)
        histogram_ax.spines[["top", "right"]].set_visible(False)
        letter(histogram_ax, letters[column], f"{name}, {MODALITY_NAMES[modality]}")

        # Second row: the experimental input, drawn for display.
        if modality == "stem":
            # The identifier of a STEM material ends with the Miller indices of the plane of its image, here 001.
            draw_stem_image(image_ax, structure["target_poscar"], structure["atomic_numbers"], material.split("_")[-1])
        else:
            draw_xrd_pattern(image_ax, material)
            image_ax.tick_params(labelsize=6, length=2.5, pad=2)
        letter(image_ax, letters[4 + column], IMAGE_TITLES[modality])

        # Third row: the material, which is the true structure, with a badge for every element below it.
        draw_shapes(structure_ax, structure["drawing"])          # vector shapes, centred in a square
        letter(structure_ax, letters[8 + column], "Material")
        draw_element_badges(structure_ax, structure["elements"], y=-0.08, fontsize=6.5, step=0.3)

    # One line above the histograms says what the two colours mean.
    fig.legend(handles=[Patch(facecolor=colour, alpha=0.5, edgecolor=colour, label=f"Prompt: {label.lower()}")
                        for colour, label in RUNS.values()],
               loc="upper center", bbox_to_anchor=(0.5225, 1.0), ncol=2, frameon=False, fontsize=7, columnspacing=2.5)

    fig.savefig(HERE / "figure_4_image_histograms.pdf")
    fig.savefig(HERE / "figure_4_image_histograms.png", dpi=300)
    shutil.copy(HERE / "figure_4_image_histograms.pdf", PAPER_COPY)
    (HERE / "figure_4_data.json").write_text(json.dumps(data, indent=1))
    for material, entry in data["materials"].items():
        print(material, {run: (round(entry[run]["mean_error"], 3), round(entry[run]["entropy"], 3)) for run in RUNS})
    print("wrote the figure to", HERE, "and", PAPER_COPY)


if __name__ == "__main__":
    main()
