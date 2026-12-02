"""Compare the new alpaca datasets of Experiment 1 with the earlier datasets.

For every new dataset that has an earlier counterpart, this takes the materials that are
in both and counts how many have exactly the same input text and the same output text.

Run     sbatch make_alpaca_datasets.sbatch    # makes the datasets, then runs this check
        or, on a node with the ARM environment:
        /data/ccamp104/envs/atomgpt-arm/bin/python check_against_old_text.py

The earlier datasets are read from two places:
  datasets/hugging_face_source/   copies of the Hugging Face datasets
  Kamal Choudhary's folders       for the datasets that have no copy there

No earlier dataset holds the formula and the space group without the signal, so the
formula_spg datasets have nothing to be compared with. XRD has only an earlier
dataset with the signal and without the space group.

What to expect:
  - Datasets with a signal (formula_signal, formula_signal_spg): the input differs for
    every material, on purpose. The new signal line is worded as a figure label
    ("IR spectrum, up to 20 tallest peaks, wavenumber 0-2000 cm-1 (intensity, tallest
    = 1): 523 (0.17), ..."), the earlier one as a sentence ("The infrared (IR) spectrum
    shows main peaks at: 523 cm-1(0.17), ..."). The UV-Vis peaks also come from the
    whole spectrum (0 to 15 eV), the earlier ones from 0 to 10 eV.
  - Datasets without a signal (formula): the input should be the same for every material.
  - Output: should be the same for every material. The earlier text writes some zero
    coordinates as -0.000, the new text always writes 0.000; the comparison treats the
    two as the same.

The peaks themselves were checked before the signal line was reworded: with the earlier
wording (and the earlier UV-Vis range) the input was the same for every shared material
of every dataset (Slurm job 23655, 2026-12-01).
"""
import json
from pathlib import Path

from datasets import load_from_disk

from make_alpaca_datasets import CONFIGURATIONS, MODALITIES

HERE = Path(__file__).resolve().parent
HUGGING_FACE = HERE.parent / "hugging_face_source"
KAMAL = Path("/data/kchoudh2/work/spectragpt/text_only")

# OLD[modality][configuration] is the folder of the earlier dataset.
OLD = {
    "ir": {
        "formula": KAMAL / "formula_only/data/ir_fonly",
        "formula_signal": HUGGING_FACE / "irgpt_dft_nosg",
        "formula_signal_spg": KAMAL / "with_spg/data/ir",
    },
    "raman": {
        "formula": KAMAL / "formula_only/data/raman_fonly",
        "formula_signal": HUGGING_FACE / "ramangpt_dft_nosg",
        "formula_signal_spg": KAMAL / "with_spg/data/raman",
    },
    "ins": {
        "formula": KAMAL / "formula_only/data/ins_fonly",
        "formula_signal": HUGGING_FACE / "insgpt_dft_nosg",
        "formula_signal_spg": HUGGING_FACE / "insgpt_dft",
    },
    "uvvis": {
        "formula": KAMAL / "formula_only/data/uvvis_fonly",
        "formula_signal": HUGGING_FACE / "uvvisgpt_dft_nosg",
        "formula_signal_spg": HUGGING_FACE / "uvvisgpt_dft",
    },
    "nqr": {
        "formula": KAMAL / "formula_only/data/nqr_fonly",
        "formula_signal": HUGGING_FACE / "nqrgpt_dft_nosg",
        "formula_signal_spg": HUGGING_FACE / "nqrgpt_dft",
    },
    "xrd": {
        "formula_signal": HUGGING_FACE / "diffractgpt_jarvis_dft",
    },
    "edos": {
        "formula": KAMAL / "formula_only/data/edos_fonly",
        "formula_signal": KAMAL / "without_spg/data/edos_nosg",
    },
}


def read_rows(folder):
    """All rows of a dataset, of every split, as {material id: row}.

    The folder is either a saved Hugging Face dataset or holds train.json, val.json and test.json.
    """
    rows = {}
    if (folder / "dataset_dict.json").exists():
        for split in load_from_disk(str(folder)).values():
            for row in split:
                rows[row["id"]] = row
    else:
        for file in sorted(folder.glob("*.json")):
            for row in json.loads(file.read_text()):
                rows[row["id"]] = row
    return rows


def without_minus_zero(text):
    """The earlier text writes some zero coordinates as -0.000; the new text always writes 0.000."""
    return text.replace("-0.000", "0.000")


for modality in MODALITIES:
    for configuration in CONFIGURATIONS:
        new_folder = HERE / modality / configuration
        if not new_folder.exists():
            print(f"{modality} {configuration}: not made yet")
            continue
        new = read_rows(new_folder)
        if configuration not in OLD[modality]:
            print(f"{modality} {configuration}: {len(new)} materials; no earlier dataset to compare with")
            continue

        old = read_rows(OLD[modality][configuration])
        shared = [material_id for material_id in new if material_id in old]
        same_input = [material_id for material_id in shared if new[material_id]["input"] == old[material_id]["input"]]
        same_output = [
            material_id
            for material_id in shared
            if new[material_id]["output"] == without_minus_zero(old[material_id]["output"])
        ]
        print(
            f"{modality} {configuration}: {len(new)} materials, {len(shared)} also in the earlier dataset; "
            f"same input {len(same_input)}, same output {len(same_output)}"
        )

        # Show up to three materials whose input differs.
        different = [material_id for material_id in shared if material_id not in set(same_input)]
        for material_id in different[:3]:
            print(f"    {material_id}")
            print(f"      old: {old[material_id]['input']!r}")
            print(f"      new: {new[material_id]['input']!r}")
