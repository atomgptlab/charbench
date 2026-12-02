"""Make the 28 alpaca datasets of Experiment 1.

Reads   datasets/crystal_pattern_pairs/<modality>.json
        (one record per material: its structure and its signal)

Writes  datasets/experiment_1/<modality>/<configuration>/
        a Hugging Face DatasetDict (open it with datasets.load_from_disk) with the
        splits train, validation and test and the columns instruction, input, output, id.
        This is the folder that AtomGPT's config key `alpaca_dataset_path` points at.

        modalities      ir  raman  ins  uvvis  nqr  xrd  edos
        configurations  formula              the prompt holds the chemical formula
                        formula_spg          formula + space group number
                        formula_signal       formula + signal
                        formula_signal_spg   formula + space group number + signal

Run     sbatch make_alpaca_datasets.sbatch              # all seven modalities, then the check
        sbatch make_alpaca_datasets.sbatch ir nqr       # only these
        A modality whose four folders exist is skipped; --force makes it again.
        The script needs spglib, which the ARM environment has and the login-node
        environment does not, so it runs as a Slurm job.

The four configurations of one modality hold the same materials in the same splits
and the same output text. They differ only in the input text.

The signal line of the input is written like the label of a figure. It says what the
signal is, how many peaks are listed, the range and unit of the position, and what the
number in parentheses is, for example:

    IR spectrum, up to 20 tallest peaks, wavenumber 0-2000 cm-1 (intensity, tallest = 1): 523 (0.17), 593 (0.27).

The peaks themselves are found the way the earlier SpectraGPT and DiffractGPT datasets
found them, with one change: the UV-Vis peaks are taken from the whole spectrum (0 to
15 eV), not from 0 to 10 eV. The earlier datasets worded the signal line differently
("The infrared (IR) spectrum shows main peaks at: 523 cm-1(0.17), 593 cm-1(0.27).").

The output text is the earlier one with one change: a coordinate of the structure is
never written -0.000, always 0.000.

check_against_old_text.py compares the new text with the earlier text.
"""
import argparse
import json
import random
import shutil
from pathlib import Path

import numpy as np
from datasets import Dataset, DatasetDict
from jarvis.analysis.diffraction.xrd import XRD
from jarvis.analysis.structure.spacegroup import Spacegroup3D
from jarvis.core.atoms import Atoms
from scipy.signal import find_peaks

HERE = Path(__file__).resolve().parent
PAIRS = HERE.parent / "crystal_pattern_pairs"

SEED = 676767
XRD_SIZE = 16000   # XRD uses this many of its 81,526 materials, drawn at random
EDOS_SIZE = 16000  # eDOS uses this many of its ~55,659 materials, drawn at random

MODALITIES = ["ir", "raman", "ins", "uvvis", "nqr", "xrd", "edos"]
CONFIGURATIONS = ["formula", "formula_spg", "formula_signal", "formula_signal_spg"]

INSTRUCTION = "Below is a description of a material."
TASK = "Generate atomic structure description with lattice lengths, angles, coordinates and atom types."


# ---------------------------------------------------------------------------
# The signal sentence of each modality.
# ---------------------------------------------------------------------------


def main_peaks(x, y):
    """The main peaks of a spectrum as a list of (position, height), ordered by position.

    The spectrum is scaled so that its largest value is 1. A peak counts if it is at
    least 0.01 high and stands out from its surroundings by at least 0.05. If there are
    more than 20 such peaks, the 20 tallest are kept.
    """
    y = np.array(y, dtype=float)
    if y.max() > 0:
        y = y / y.max()
    peaks, _ = find_peaks(y, height=0.01, prominence=0.05)
    if len(peaks) == 0:
        peaks = np.array([np.argmax(y)])  # no peak stands out: take the largest point
    tallest_first = peaks[np.argsort(y[peaks])[::-1]]
    peaks = np.sort(tallest_first[:20])
    # "+ 0.0" turns a height of -0.0 into 0.0 (a spectrum that is zero everywhere holds -0.0 values).
    return [(float(x[p]), round(float(y[p]), 2) + 0.0) for p in peaks]


def ir_sentence(record):
    x = np.linspace(0, 2000, 200)  # the 200 stored values lie at 0 to 2000 cm-1
    peaks = main_peaks(x, record["pattern"])
    text = ", ".join(f"{round(position)} ({height})" for position, height in peaks)
    return f"IR spectrum, up to 20 tallest peaks, wavenumber 0-2000 cm-1 (intensity, tallest = 1): {text}."


def raman_sentence(record):
    x = np.linspace(50, 1000, 200)  # the 200 stored values lie at 50 to 1000 cm-1
    peaks = main_peaks(x, record["pattern"])
    text = ", ".join(f"{round(position)} ({height})" for position, height in peaks)
    return f"Raman spectrum, up to 20 tallest peaks, Raman shift 50-1000 cm-1 (intensity, tallest = 1): {text}."


def ins_sentence(record):
    x = np.linspace(0, 1000, 200)  # the 200 stored values lie at 0 to 1000 cm-1
    peaks = main_peaks(x, record["pattern"])
    text = ", ".join(f"{round(position)} ({height})" for position, height in peaks)
    return (
        "Inelastic neutron scattering spectrum, up to 20 tallest peaks, "
        f"energy transfer 0-1000 cm-1 (intensity, tallest = 1): {text}."
    )


def uvvis_sentence(record):
    x = np.linspace(0, 15, 300)  # the 300 stored values lie at 0 to 15 eV
    # The earlier datasets used only the first 200 values (0 to 10 eV); this uses all of them.
    peaks = main_peaks(x, record["pattern"])
    text = ", ".join(f"{position:.2f} ({height})" for position, height in peaks)
    return f"UV-Vis absorption spectrum, up to 20 tallest peaks, photon energy 0-15 eV (intensity, tallest = 1): {text}."


def edos_sentence(record):
    x = np.linspace(-5, 10, 300)  # the 300 stored values lie at -5 to 10 eV
    peaks = main_peaks(x, record["pattern"])
    text = ", ".join(f"{position:.2f} ({height})" for position, height in peaks)
    return f"Electronic density of states, up to 20 tallest peaks, energy -5 to 10 eV (intensity, tallest = 1): {text}."


def nqr_sentence(record):
    # The pattern is already a list of lines, ordered by frequency.
    text = ", ".join(f"{line['frequency_MHz']:.1f} ({line['element']})" for line in record["pattern"])
    return f"NQR lines, up to 20 highest, frequency in MHz (element of the nucleus): {text}."


def xrd_sentence(record):
    """The XRD pattern is simulated here from the structure.

    The pattern stored in xrd.json is on a 0.3 degree grid, which is too coarse to give
    the peak positions of the earlier datasets. Same steps as make_diffractgpt_prompt in
    atomgpt/atomgpt/scripts/diffractgpt/dataset_atomgpt_spectra2.py.
    """
    atoms = Atoms.from_dict(record["atoms"])
    angles, _, intensities = XRD(thetas=[0, 90]).simulate(atoms=atoms)
    intensities = np.array(intensities) / np.max(intensities)

    # Put every reflection on a grid of 0.0, 0.1, ..., 89.9 degrees as a Gaussian 0.1 degree wide.
    x = np.arange(0, 90, 0.1)
    y = np.zeros(len(x))
    for angle, intensity in zip(angles, intensities):
        y += intensity * np.exp(-0.5 * ((x - angle) / 0.1) ** 2)

    peaks = main_peaks(x, y)
    text = ", ".join(f"{round(position, 2)} ({height})" for position, height in peaks)
    return f"Powder XRD pattern, Cu K-alpha, up to 20 tallest peaks, 2-theta 0-90 degrees (intensity, tallest = 1): {text}."


SIGNAL_SENTENCE = {
    "ir": ir_sentence,
    "raman": raman_sentence,
    "ins": ins_sentence,
    "uvvis": uvvis_sentence,
    "edos": edos_sentence,
    "nqr": nqr_sentence,
    "xrd": xrd_sentence,
}


# ---------------------------------------------------------------------------
# The rest of the text.
# ---------------------------------------------------------------------------


def crystal_string(atoms):
    """The structure as text: lattice lengths, lattice angles, then one line per atom.

    Same format as get_crystal_string_t in AtomGPT, with one change: a coordinate that
    rounds to zero from below is written 0.000, not -0.000.
    """
    lengths = " ".join(f"{length:.2f}" for length in atoms.lattice.abc)
    angles = " ".join(str(int(angle)) for angle in atoms.lattice.angles)
    atom_lines = [
        element + " " + " ".join(f"{coordinate:.3f}" for coordinate in position)
        for element, position in zip(atoms.elements, atoms.frac_coords)
    ]
    text = lengths + "\n" + angles + "\n" + "\n".join(atom_lines)
    return text.replace("-0.000", "0.000")


def make_rows(modality, record):
    """The four alpaca rows of one material: {configuration: row}."""
    atoms = Atoms.from_dict(record["atoms"])
    formula = f"The chemical formula is: {record['formula']}."
    # symprec=0.01 is the tolerance that gives the space group numbers of the earlier datasets.
    space_group = f"The space group number is: {Spacegroup3D(atoms, symprec=0.01).space_group_number}."
    signal = SIGNAL_SENTENCE[modality](record)

    input_lines = {
        "formula": [formula, TASK],
        "formula_spg": [formula, space_group, TASK],
        "formula_signal": [formula, signal, TASK],
        "formula_signal_spg": [formula, space_group, signal, TASK],
    }
    output = crystal_string(atoms)
    return {
        configuration: {"instruction": INSTRUCTION, "input": "\n".join(lines), "output": output, "id": record["id"]}
        for configuration, lines in input_lines.items()
    }


def split_records(modality, records):
    """Put the materials in a random order and cut it into train, validation and test (80/10/10)."""
    records = sorted(records, key=lambda record: record["id"])
    random.Random(SEED).shuffle(records)
    if modality == "xrd":
        records = records[:XRD_SIZE]
    elif modality == "edos":
        records = records[:EDOS_SIZE]
    n_train = len(records) * 8 // 10
    n_validation = len(records) // 10
    return {
        "train": records[:n_train],
        "validation": records[n_train : n_train + n_validation],
        "test": records[n_train + n_validation :],
    }


def make_modality(modality):
    """Write the four datasets of one modality."""
    records = json.loads((PAIRS / f"{modality}.json").read_text())["records"]
    splits = split_records(modality, records)

    # rows[configuration][split] is the list of rows of one split of one dataset.
    rows = {configuration: {split: [] for split in splits} for configuration in CONFIGURATIONS}
    for split, materials in splits.items():
        for record in materials:
            for configuration, row in make_rows(modality, record).items():
                rows[configuration][split].append(row)
        print(f"{modality}: wrote the text of the {len(materials)} {split} materials", flush=True)

    for configuration in CONFIGURATIONS:
        folder = HERE / modality / configuration
        if folder.exists():
            shutil.rmtree(folder)
        dataset = DatasetDict({split: Dataset.from_list(rows[configuration][split]) for split in splits})
        dataset.save_to_disk(str(folder))
        print(f"{modality}: saved {folder}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Make the alpaca datasets of Experiment 1.")
    parser.add_argument("modalities", nargs="*", help=f"which modalities to make: {' '.join(MODALITIES)} (default: all six)")
    parser.add_argument("--force", action="store_true", help="make a modality again even if its four folders exist")
    arguments = parser.parse_args()
    unknown = [modality for modality in arguments.modalities if modality not in MODALITIES]
    if unknown:
        parser.error(f"unknown modality: {' '.join(unknown)}. Choose from: {' '.join(MODALITIES)}")

    for modality in arguments.modalities or MODALITIES:
        done = all((HERE / modality / configuration / "dataset_dict.json").exists() for configuration in CONFIGURATIONS)
        if done and not arguments.force:
            print(f"{modality}: the four datasets exist, skipped (use --force to make them again)", flush=True)
            continue
        make_modality(modality)
