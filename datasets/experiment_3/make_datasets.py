"""Make the datasets of Experiment 3 (vision versus text).

Reads   datasets/crystal_pattern_pairs/xrd.json   (structures; the XRD pattern is simulated here)
        datasets/crystal_pattern_pairs/stem.json  (structures and their simulated STEM images)
        datasets/crystal_pattern_pairs/{ir,raman,ins,uvvis,edos,nqr}.json  (structures and their spectra or NQR lines)

Writes  datasets/experiment_3/<modality>/text/<configuration>/
            the four configurations of Experiment 1, the signal written as text:
            formula, formula_spg, formula_signal, formula_signal_spg
        datasets/experiment_3/<modality>/image/<configuration>/
            formula_signal, formula_signal_spg: the signal is an image (column "image"),
            and the text is that of formula or formula_spg
        datasets/experiment_3/<modality>/materials.json
            the ids in each split, and the checks of this build

        Each dataset is a Hugging Face DatasetDict (open it with datasets.load_from_disk)
        with the splits train, validation and test and the columns instruction, input,
        output, id (and image). This is the folder AtomGPT's `alpaca_dataset_path` points at.

        modalities  xrd   3,507 materials drawn at random from the 81,526 of xrd.json
                    stem  all 3,507 materials of stem.json (two-dimensional C2DB materials)
                    ir, raman, ins, uvvis, edos, nqr   3,507 materials drawn at random from each file;
                          the image is the spectrum as a line plot, or the NQR lines as labelled sticks

Run     sbatch make_datasets.sbatch              # both modalities
        sbatch make_datasets.sbatch stem         # only this one
        A modality whose datasets exist is skipped; --force makes it again.
        It needs spglib, which the ARM environment has, so it runs as a Slurm job.

The text is made exactly as in Experiment 1 (datasets/experiment_1/make_alpaca_datasets.py):
same instruction, formula and space group lines, the same XRD signal line, and the same
structure text. Only the STEM signal line is new. It lists the atomic columns found in
the STEM image: their position in angstrom and their brightness. It says nothing about
the lattice, since a real STEM image does not show the unit cell either.

The materials are split 80/10/10 the way Experiment 1 splits them (sorted by id,
shuffled with seed 676767). All datasets of a modality hold the same materials in the
same splits and the same output text.
"""
import argparse
import base64
import io
import json
import random
import shutil
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from datasets import Dataset, DatasetDict, Features, Image, Value
from jarvis.analysis.diffraction.xrd import XRD
from jarvis.analysis.structure.spacegroup import Spacegroup3D
from jarvis.core.atoms import Atoms
from PIL import Image as PILImage
from scipy.ndimage import gaussian_filter
from skimage.feature import peak_local_max

HERE = Path(__file__).resolve().parent
PAIRS = HERE.parent / "crystal_pattern_pairs"

# The text of Experiment 1 is reused, so that the two experiments word everything the same.
sys.path.insert(0, str(HERE.parent / "experiment_1"))
from make_alpaca_datasets import INSTRUCTION, SEED, SIGNAL_SENTENCE, TASK, crystal_string, xrd_sentence  # noqa: E402

MODALITIES = ["xrd", "stem", "ir", "raman", "ins", "uvvis", "edos", "nqr"]
TEXT_CONFIGURATIONS = ["formula", "formula_spg", "formula_signal", "formula_signal_spg"]
IMAGE_CONFIGURATIONS = ["formula_signal", "formula_signal_spg"]
SPLITS = ["train", "validation", "test"]

N_MATERIALS = 3507  # every modality has this many: all of STEM, and as many drawn from XRD

# The STEM images are 256 x 256 pixels of 0.05 angstrom: a 12.8 angstrom field of view.
# 0.05 is the pixel size of AtomGPT's STEM simulation (vision_dataset.py). The size is
# not stored with the images, so the build checks it: see check_pixel_size.
PIXEL_SIZE = 0.05
MAX_COLUMNS = 50  # the STEM signal line lists at most this many columns, the brightest


# ---------------------------------------------------------------------------
# XRD
# ---------------------------------------------------------------------------


def xrd_curve(atoms):
    """The XRD pattern of a structure on a 0.1 degree grid, tallest point = 1.

    The same steps as xrd_sentence of Experiment 1, which finds its peaks in this curve.
    """
    angles, _, intensities = XRD(thetas=[0, 90]).simulate(atoms=atoms)
    intensities = np.array(intensities) / np.max(intensities)
    x = np.arange(0, 90, 0.1)
    y = np.zeros(len(x))
    for angle, intensity in zip(angles, intensities):
        y += intensity * np.exp(-0.5 * ((x - angle) / 0.1) ** 2)
    return x, y / y.max()


def xrd_image(atoms):
    """The XRD pattern drawn as a 256 x 256 picture: one black line, axis labels, nothing else."""
    x, y = xrd_curve(atoms)
    figure, axes = plt.subplots(figsize=(2.56, 2.56), dpi=100)
    axes.plot(x, y, color="black", linewidth=0.8)
    axes.set_xlim(0, 90)
    axes.set_ylim(0, 1.05)
    axes.set_xlabel("2θ (degrees)", fontsize=7)
    axes.set_ylabel("Relative intensity", fontsize=7)
    axes.tick_params(labelsize=6)
    figure.tight_layout()
    png = io.BytesIO()
    figure.savefig(png, format="png", dpi=100)
    plt.close(figure)
    return PILImage.open(png).convert("RGB")


# ---------------------------------------------------------------------------
# Spectra (IR, Raman, INS, UV-Vis, eDOS) and NQR
# ---------------------------------------------------------------------------

# The stored values of each spectrum lie evenly between these two ends (the same ends
# as in the signal sentences of Experiment 1): (first x, last x, x-axis label)
SPECTRUM_AXES = {
    "ir": (0, 2000, "Wavenumber (cm$^{-1}$)"),
    "raman": (50, 1000, "Raman shift (cm$^{-1}$)"),
    "ins": (0, 1000, "Energy transfer (cm$^{-1}$)"),
    "uvvis": (0, 15, "Photon energy (eV)"),
    "edos": (-5, 10, "Energy (eV)"),
}


def figure_to_image(figure):
    """A matplotlib figure of 2.56 x 2.56 inches as a 256 x 256 picture."""
    figure.tight_layout()
    png = io.BytesIO()
    figure.savefig(png, format="png", dpi=100)
    plt.close(figure)
    return PILImage.open(png).convert("RGB")


def spectrum_image(modality, record):
    """A spectrum drawn the way xrd_image draws the XRD pattern: one black line, tallest point = 1."""
    first, last, x_label = SPECTRUM_AXES[modality]
    y = np.array(record["pattern"], dtype=float)
    if y.max() > 0:
        y = y / y.max()
    x = np.linspace(first, last, len(y))
    figure, axes = plt.subplots(figsize=(2.56, 2.56), dpi=100)
    axes.plot(x, y, color="black", linewidth=0.8)
    axes.set_xlim(first, last)
    axes.set_ylim(min(0, float(y.min())), 1.05)
    axes.set_xlabel(x_label, fontsize=7)
    axes.set_ylabel("Relative intensity", fontsize=7)
    axes.tick_params(labelsize=6)
    return figure_to_image(figure)


def nqr_image(record):
    """The NQR lines drawn as sticks, each labelled with the element of its nucleus.

    The lines carry no intensity, so every stick has the same height. The picture
    shows the same lines as the NQR signal sentence of Experiment 1.
    """
    lines = record["pattern"]
    largest = max(line["frequency_MHz"] for line in lines)
    figure, axes = plt.subplots(figsize=(2.56, 2.56), dpi=100)
    for line in lines:
        axes.plot([line["frequency_MHz"]] * 2, [0, 1], color="black", linewidth=0.8)
        axes.text(line["frequency_MHz"], 1.02, line["element"], fontsize=6, ha="center", va="bottom")
    axes.set_xlim(0, 1.1 * largest if largest > 0 else 1)
    axes.set_ylim(0, 1.2)
    axes.set_yticks([])
    axes.set_xlabel("Frequency (MHz)", fontsize=7)
    axes.tick_params(labelsize=6)
    return figure_to_image(figure)


# ---------------------------------------------------------------------------
# STEM
# ---------------------------------------------------------------------------


def stem_image(record):
    """The STEM image stored in stem.json (a grayscale PNG as base64 text)."""
    return PILImage.open(io.BytesIO(base64.b64decode(record["pattern"])))


def stem_columns(image):
    """The atomic columns seen in a STEM image, as a list of (x, y, brightness).

    A column is a bright spot. The image is smoothed first, because it carries noise
    that would otherwise make one column look like several spots. Spots closer than
    1 angstrom count as one. x and y are in angstrom from the top left corner;
    brightness is the height of the spot, the brightest = 1. At most MAX_COLUMNS
    columns are kept, the brightest, ordered by y and then x.
    """
    smooth = gaussian_filter(np.asarray(image, dtype=float), sigma=2)
    rows_and_columns = peak_local_max(smooth, min_distance=round(1.0 / PIXEL_SIZE), threshold_rel=0.2)
    heights = smooth[rows_and_columns[:, 0], rows_and_columns[:, 1]]
    brightest_first = np.argsort(heights)[::-1][:MAX_COLUMNS]
    columns = [
        (float(rows_and_columns[i, 1] * PIXEL_SIZE), float(rows_and_columns[i, 0] * PIXEL_SIZE), float(heights[i] / heights.max()))
        for i in brightest_first
    ]
    return sorted(columns, key=lambda column: (round(column[1], 2), column[0]))


def stem_sentence(columns):
    field = 256 * PIXEL_SIZE
    # "+ 0.0" turns -0.0 into 0.0
    text = ", ".join(f"{x:.2f} {y:.2f} ({round(brightness, 2) + 0.0})" for x, y, brightness in columns)
    return (
        f"STEM image, up to {MAX_COLUMNS} brightest atomic columns, position x y in angstrom "
        f"from the top left corner of a {field:.1f} x {field:.1f} angstrom view (brightness, brightest = 1): {text}."
    )


def nearest_column_distance(columns):
    """The median distance from a column found in the image to its nearest neighbour, in angstrom."""
    xy = np.array([(x, y) for x, y, _ in columns])
    if len(xy) < 2:
        return None
    distances = np.linalg.norm(xy[:, None, :] - xy[None, :, :], axis=2)
    np.fill_diagonal(distances, np.inf)
    return float(np.median(distances.min(axis=1)))


def shortest_column_distance(atoms):
    """The shortest distance between two atomic columns of the structure seen from above, in angstrom.

    Atoms that lie on top of each other (closer than 0.3 angstrom seen from above) form one column.
    """
    lattice = np.array(atoms.lattice_mat)
    xy = np.array(atoms.cart_coords)[:, :2]
    shifts = [i * lattice[0, :2] + j * lattice[1, :2] for i in (-1, 0, 1) for j in (-1, 0, 1)]
    neighbours = np.concatenate([xy + shift for shift in shifts])
    distances = np.linalg.norm(xy[:, None, :] - neighbours[None, :, :], axis=2)
    return float(distances[distances > 0.3].min())


def check_pixel_size(ratios):
    """Compare the column spacing seen in the images with the spacing in the structures.

    With the right pixel size the two agree for most materials, so their ratio is near 1.
    A wrong pixel size shows as a ratio far from 1 for every material.
    """
    ratios = [ratio for ratio in ratios if ratio is not None]
    median = float(np.median(ratios))
    print(f"stem: column spacing in the image / in the structure, median over {len(ratios)} materials: {median:.2f}", flush=True)
    if not 0.8 < median < 1.25:
        print(f"stem: WARNING the pixel size {PIXEL_SIZE} angstrom looks wrong; the positions in the text are off by this factor", flush=True)
    return {"pixel_size_angstrom": PIXEL_SIZE, "median_spacing_ratio": round(median, 3), "n_materials": len(ratios)}


# ---------------------------------------------------------------------------
# The rows of the datasets
# ---------------------------------------------------------------------------


def make_rows(modality, record):
    """The rows of one material: ({configuration: text row}, {configuration: image row}, check value)."""
    atoms = Atoms.from_dict(record["atoms"])
    formula = f"The chemical formula is: {record['formula']}."
    # symprec=0.01 is the tolerance Experiment 1 uses.
    space_group = f"The space group number is: {Spacegroup3D(atoms, symprec=0.01).space_group_number}."

    check = None
    if modality == "xrd":
        signal = xrd_sentence(record)
        image = xrd_image(atoms)
    elif modality == "nqr":
        signal = SIGNAL_SENTENCE[modality](record)
        image = nqr_image(record)
    elif modality in SPECTRUM_AXES:
        signal = SIGNAL_SENTENCE[modality](record)
        image = spectrum_image(modality, record)
    else:
        image = stem_image(record)
        columns = stem_columns(image)
        signal = stem_sentence(columns)
        spacing = nearest_column_distance(columns)
        check = None if spacing is None else spacing / shortest_column_distance(atoms)
        image = image.convert("RGB")  # the vision models expect three colour channels

    text_lines = {
        "formula": [formula, TASK],
        "formula_spg": [formula, space_group, TASK],
        "formula_signal": [formula, signal, TASK],
        "formula_signal_spg": [formula, space_group, signal, TASK],
    }
    # The image takes the place of the signal line.
    image_lines = {
        "formula_signal": [formula, TASK],
        "formula_signal_spg": [formula, space_group, TASK],
    }
    output = crystal_string(atoms)
    text_rows = {
        configuration: {"instruction": INSTRUCTION, "input": "\n".join(lines), "output": output, "id": record["id"]}
        for configuration, lines in text_lines.items()
    }
    image_rows = {
        configuration: {"instruction": INSTRUCTION, "input": "\n".join(lines), "output": output, "id": record["id"], "image": image}
        for configuration, lines in image_lines.items()
    }
    return text_rows, image_rows, check


def split_records(records):
    """Put the materials in a random order, keep N_MATERIALS, and cut into train, validation and test (80/10/10)."""
    records = sorted(records, key=lambda record: record["id"])
    random.Random(SEED).shuffle(records)
    records = records[:N_MATERIALS]
    n_train = len(records) * 8 // 10
    n_validation = len(records) // 10
    return {
        "train": records[:n_train],
        "validation": records[n_train : n_train + n_validation],
        "test": records[n_train + n_validation :],
    }


TEXT_FEATURES = Features({"instruction": Value("string"), "input": Value("string"), "output": Value("string"), "id": Value("string")})
IMAGE_FEATURES = Features({**TEXT_FEATURES, "image": Image()})


def save(rows, folder, features):
    """Save {split: rows} as a DatasetDict in folder."""
    if folder.exists():
        shutil.rmtree(folder)
    DatasetDict({split: Dataset.from_list(rows[split], features=features) for split in SPLITS}).save_to_disk(str(folder))
    print(f"saved {folder}", flush=True)


def make_modality(modality):
    """Write the datasets of one modality."""
    records = json.loads((PAIRS / f"{modality}.json").read_text())["records"]
    splits = split_records(records)

    text_rows = {configuration: {split: [] for split in SPLITS} for configuration in TEXT_CONFIGURATIONS}
    image_rows = {configuration: {split: [] for split in SPLITS} for configuration in IMAGE_CONFIGURATIONS}
    checks = []
    for split, materials in splits.items():
        for record in materials:
            text, image, check = make_rows(modality, record)
            for configuration, row in text.items():
                text_rows[configuration][split].append(row)
            for configuration, row in image.items():
                image_rows[configuration][split].append(row)
            checks.append(check)
        print(f"{modality}: made the rows of the {len(materials)} {split} materials", flush=True)

    for configuration in TEXT_CONFIGURATIONS:
        save(text_rows[configuration], HERE / modality / "text" / configuration, TEXT_FEATURES)
    for configuration in IMAGE_CONFIGURATIONS:
        save(image_rows[configuration], HERE / modality / "image" / configuration, IMAGE_FEATURES)

    materials = {
        "modality": modality,
        "source": str(PAIRS / f"{modality}.json"),
        "n_materials": sum(len(materials) for materials in splits.values()),
        "seed": SEED,
        "splits": {split: [record["id"] for record in materials] for split, materials in splits.items()},
    }
    if modality == "stem":
        materials["pixel_size_check"] = check_pixel_size(checks)
    (HERE / modality / "materials.json").write_text(json.dumps(materials, indent=1) + "\n")


def is_done(modality):
    folders = [HERE / modality / "text" / c for c in TEXT_CONFIGURATIONS] + [HERE / modality / "image" / c for c in IMAGE_CONFIGURATIONS]
    return all((folder / "dataset_dict.json").exists() for folder in folders)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Make the datasets of Experiment 3.")
    parser.add_argument("modalities", nargs="*", help=f"which modalities to make: {' '.join(MODALITIES)} (default: all)")
    parser.add_argument("--force", action="store_true", help="make a modality again even if its datasets exist")
    arguments = parser.parse_args()
    unknown = [modality for modality in arguments.modalities if modality not in MODALITIES]
    if unknown:
        parser.error(f"unknown modality: {' '.join(unknown)}. Choose from: {' '.join(MODALITIES)}")

    for modality in arguments.modalities or MODALITIES:
        if is_done(modality) and not arguments.force:
            print(f"{modality}: the datasets exist, skipped (use --force to make them again)", flush=True)
            continue
        make_modality(modality)
