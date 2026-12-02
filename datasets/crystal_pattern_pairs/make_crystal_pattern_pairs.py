"""Build the eight crystal-pattern pair datasets of CharacterizationBench.

Writes  ir.json  uvvis.json  ins.json  edos.json  raman.json  nqr.json  stem.json  xrd.json
        next to this script. Each file is {"metadata": {...}, "records": [...]}:
        the metadata is indented, and every record sits on one line.
        A record is one material: its ids, formula, split, crystal structure and pattern.

Run     conda activate atomgpt
        python make_crystal_pattern_pairs.py                # all seven
        python make_crystal_pattern_pairs.py ir nqr         # only these
        python make_crystal_pattern_pairs.py --limit 50     # trial: 50 records each, written to trial/
        sbatch make_crystal_pattern_pairs.sbatch            # the full run, as a Slurm job

Resume  A dataset whose file already exists is skipped (--force rebuilds it).
        Downloads, the two files that exist only on the cluster, and every simulated
        XRD pattern are kept in cache/, so a rerun continues where the last run stopped.

Sources Public wherever a public copy exists. Two inputs are not public and are read
        from Kamal Choudhary's folders on the cluster: the INS spectra, and the list of
        the 1,000 XRD test materials. Both are named in the metadata of their dataset.
"""
import argparse
import base64
import csv
import hashlib
import io
import json
import multiprocessing
import os
import re
import shutil
import socket
import subprocess
import traceback
import zipfile
from collections import Counter
from datetime import date
from functools import lru_cache
from importlib.metadata import version
from pathlib import Path

import numpy as np
import requests
from datasets import load_dataset
from huggingface_hub import HfApi
from jarvis.analysis.diffraction.xrd import XRD
from jarvis.core.atoms import Atoms
from jarvis.core.utils import get_cache_dir
from jarvis.db.figshare import data, get_db_info

HERE = Path(__file__).resolve().parent
CACHE = HERE / "cache"

# Public files.
IR_URL = "https://ndownloader.figshare.com/files/67810092"  # ir_id_prop.json.zip
RAMAN_URL = "https://ndownloader.figshare.com/files/67810095"  # raman_id_prop.json.zip
UVVIS_URL = (
    "https://raw.githubusercontent.com/atomgptlab/jarvis_leaderboard/main/"
    "jarvis_leaderboard/benchmarks/AI/Spectra/mbjdiel_dielectric.json.zip"
)

# Files on the cluster. The first three are only compared with the public copies.
# The last two have no public copy and are read (through a copy kept in cache/).
IR_ON_CLUSTER = "/data/kchoudh2/extra_smooth/prebuilt/ir_id_prop.json"
RAMAN_ON_CLUSTER = "/data/kchoudh2/extra_smooth/prebuilt/raman_id_prop.json"
UVVIS_ON_CLUSTER = "/data/kchoudh2/extra_smooth/prebuilt/diel_id_prop.json"
INS_ON_CLUSTER = "/data/kchoudh2/work/alignn2026/datasets_build/ins_elasticdb.json"
XRD_TEST_ON_CLUSTER = (
    "/data/kchoudh2/work/spectragpt/text_only/with_spg/repro/leaderboard_contributions/"
    "diffractgpt_qwen3_4b/AI-AtomGen-diffract_a-dft_3d-test-mae.csv.zip"
)

# Hugging Face names its validation split "validation" or "val"; the datasets here say "val".
SPLIT_NAMES = {"train": "train", "validation": "val", "val": "val", "test": "test"}

# The XRD pattern is stored on this grid of 2-theta angles: 0.0, 0.3, ..., 89.7 degrees (300 values).
XRD_GRID = np.arange(0, 90, 0.3)

# NQR: element -> (nuclear spin, quadrupole moment in barn) of its main NQR isotope.
# Table and formulas copied from paper/figures/scripts/build_nqr_data.py.
NQR_ISOTOPES = {
    "Li": (1.5, -0.041), "Be": (1.5, 0.0529), "B": (1.5, 0.0407),
    "N": (1.0, 0.0204), "O": (2.5, -0.0256), "Na": (1.5, 0.104),
    "Mg": (2.5, 0.199), "Al": (2.5, 0.1466), "S": (1.5, -0.0678),
    "Cl": (1.5, -0.0817), "K": (1.5, 0.0585), "Ca": (3.5, -0.0408),
    "Sc": (3.5, -0.22), "Ti": (2.5, 0.302), "V": (3.5, -0.052),
    "Mn": (2.5, 0.33), "Co": (3.5, 0.42), "Cu": (1.5, -0.220),
    "Zn": (2.5, 0.150), "Ga": (1.5, 0.171), "Ge": (4.5, -0.196),
    "As": (1.5, 0.314), "Br": (1.5, 0.313), "Rb": (1.5, 0.132),
    "Sr": (4.5, 0.335), "Y": (0.5, 0.0), "Zr": (2.5, 0.176),
    "Nb": (4.5, -0.32), "Mo": (2.5, -0.022), "Ru": (2.5, 0.457),
    "Sb": (3.5, -0.36), "I": (2.5, -0.696), "Cs": (3.5, -0.00343),
    "Ba": (1.5, 0.245), "La": (3.5, 0.200), "Ta": (3.5, 3.17),
    "Re": (2.5, 2.07), "Au": (1.5, 0.547), "Hg": (1.5, 0.386),
    "Bi": (4.5, -0.516),
}
# Coupling constant in MHz = NQR_PREFACTOR * moment in barn * field gradient in 1e21 V/m^2.
NQR_PREFACTOR = 1.602176634e-19 * 1e-28 * 1e21 / 6.62607015e-34 / 1e6


# ---------------------------------------------------------------------------
# What does not change from run to run: the description of every dataset.
# ---------------------------------------------------------------------------

JARVIS_ATOMS = "jarvis-tools Atoms dictionary; load it with jarvis.core.atoms.Atoms.from_dict"
JARVIS_3D = "JARVIS-DFT 3D database (jarvis-tools data('dft_3d'), file jdft_3d-9-24-2025.json, doi:10.6084/m9.figshare.6815699)"

COMMON_FIELDS = {
    "id": "the id this material has in its source dataset",
    "jarvis_id": "JARVIS-DFT id (JVASP-...), or null if the material has none",
    "formula": "reduced chemical formula, computed from atoms",
    "split": "train, val or test: the split the models were trained and tested with; null if in none",
    "atoms": JARVIS_ATOMS,
    "pattern": "the signal; described in metadata.pattern",
}


def paper(role, title, authors, journal, doi, bibtex_key):
    """One entry of the papers list. bibtex_key is the key in paper/references.bib, or None."""
    return {"role": role, "title": title, "authors": authors, "journal": journal, "doi": doi, "bibtex_key": bibtex_key}


ALIGNN2 = paper(
    "describes the binned spectra used here",
    "ALIGNN 2.0: A Unified Line-Graph Neural Network Framework for Materials Screening, Force Fields, "
    "Inverse Design, Spectroscopy, and Microscopy",
    "Lee, Campbell, Ajith, Kalinin, Wolverton, Choudhary",
    "arXiv:2609.19487 (2026)",
    "10.48550/arXiv.2609.19487",
    "alignn2026",
)

STATIC = {
    "ir": {
        "modality_name": "Infrared spectroscopy",
        "ids": "id and jarvis_id are both the JARVIS-DFT 3D id.",
        "structure": {"field": "atoms", "format": JARVIS_ATOMS, "source": "the public IR file itself"},
        "pattern": {
            "kind": "binned spectrum",
            "quantity": "infrared intensity",
            "x_unit": "cm^-1",
            "x_min": 0,
            "x_max": 2000,
            "n_bins": 200,
            "broadening": "Lorentzian, full width at half maximum 12 cm^-1",
            "normalisation": "largest value of every spectrum is 1 (as in the source)",
            "stored_as": "list of 200 numbers, exactly as in the source",
        },
        "splits_source": "Hugging Face atomgptlab/irgpt_dft_nosg (train and test only; the other materials have split null)",
        "paper_table": {"total": 4805, "train": 3844, "val": 480, "test": 481},
        "papers": [
            paper(
                "origin of the calculated data",
                "High-throughput density functional perturbation theory and machine learning predictions of "
                "infrared, piezoelectric, and dielectric responses",
                "Choudhary, Garrity, Sharma, Biacchi, Hight Walker, Tavazza",
                "npj Computational Materials 6, 64 (2020)",
                "10.1038/s41524-020-0337-2",
                "choudhary2020dfptir",
            ),
            ALIGNN2,
        ],
        "lineage": [
            {"step": 1, "what": "Density functional perturbation theory calculations of JARVIS-DFT give the infrared intensity of every phonon mode.", "access": "public", "basis": "the 2020 paper"},
            {"step": 2, "what": "Kamal Choudhary's make_ir_dataset.py reads the <ir_intensity> peaks from the JARVIS XML files, broadens them with a Lorentzian (12 cm^-1) onto 200 bins from 0 to 2000 cm^-1 and normalises them; 4,805 materials.", "where": "/data/kchoudh2/Dobby_backup/rk2/DB/XMLs/VASPDASK (input), script in a closed folder", "access": "closed", "basis": "Kamal's notes, /data/kchoudh2/work/alignn2026/datasets_registry.md"},
            {"step": 3, "what": "The result is published as ir_id_prop.json.zip.", "where": "figshare doi:10.6084/m9.figshare.33325287, version 2, CC BY 4.0", "access": "public", "basis": "file read by this script"},
            {"step": 4, "what": "This script downloads that file and adds the split of every material.", "access": "public", "basis": "this script"},
        ],
        "non_public_inputs": [],
        "caveats": [
            "The Hugging Face training set holds only a train and a test split (4,325 materials). The paper's table lists 480 validation materials; here the materials in neither split have split null.",
            "The bin positions (x_min, x_max, n_bins) come from Kamal's notes, not from the file, which holds only the 200 values.",
        ],
        "record_fields": COMMON_FIELDS,
    },
    "raman": {
        "modality_name": "Raman spectroscopy",
        "ids": "id is the Materials Project id of the source. jarvis_id is the JARVIS-DFT 3D entry whose 'reference' field is that Materials Project id; null if there is none.",
        "structure": {"field": "atoms", "format": JARVIS_ATOMS, "source": "the public Raman file itself"},
        "pattern": {
            "kind": "binned spectrum",
            "quantity": "Raman intensity",
            "x_unit": "cm^-1",
            "x_min": 50,
            "x_max": 1000,
            "n_bins": 200,
            "broadening": "not recorded",
            "normalisation": "largest value of every spectrum is 1 (as in the source)",
            "stored_as": "list of 200 numbers, exactly as in the source",
        },
        "splits_source": "Hugging Face atomgptlab/ramangpt_dft_nosg",
        "paper_table": {"total": 5074, "train": 4059, "val": 507, "test": 508},
        "papers": [
            paper(
                "describes the binned spectra and the models trained on them",
                "RamanGPT: Bidirectional Mapping Between Crystal Structures and Raman Spectra with Graph Neural "
                "Networks and Generative Transformers",
                "Abel, Lee, Campbell, Choudhary",
                "arXiv:2606.03764 (2026)",
                "10.48550/arXiv.2606.03764",
                "abel_ramangpt_2026",
            ),
            paper(
                "origin of the calculated data (Computational Raman Database)",
                "High-throughput computation of Raman spectra from first principles",
                "Bagheri, Komsa",
                "Scientific Data 10, 80 (2023)",
                "10.1038/s41597-023-01988-5",
                None,
            ),
        ],
        "lineage": [
            {"step": 1, "what": "The Computational Raman Database holds calculated Raman spectra of Materials Project structures.", "access": "public", "basis": "the 2023 paper"},
            {"step": 2, "what": "JARVIS redistributes it as the 'ramandb' database.", "where": "figshare doi:10.6084/m9.figshare.29458907", "access": "public", "basis": "jarvis-tools database list; not read by this script"},
            {"step": 3, "what": "The RamanGPT preprocessing puts every spectrum on 200 bins from 50 to 1000 cm^-1 and normalises it; 5,074 materials.", "access": "closed", "basis": "Kamal's notes, /data/kchoudh2/work/alignn2026/datasets_registry.md"},
            {"step": 4, "what": "The result is published as raman_id_prop.json.zip.", "where": "figshare doi:10.6084/m9.figshare.33325290, version 2, CC BY 4.0", "access": "public", "basis": "file read by this script"},
            {"step": 5, "what": "This script downloads that file, adds the split, and looks up the JARVIS id of every material.", "access": "public", "basis": "this script"},
        ],
        "non_public_inputs": [],
        "caveats": [
            "The source ids are Materials Project ids. Many materials have no JARVIS-DFT entry, so their jarvis_id is null.",
            "When several JARVIS entries name the same Materials Project id, jarvis_id is the first (lowest number) with the same formula and number of atoms as the Raman structure, and jarvis_id_candidates lists them all. If none has the same formula and number of atoms, jarvis_id is null.",
            "The bin positions come from Kamal's notes, not from the file. The broadening is not recorded.",
        ],
        "record_fields": {
            **COMMON_FIELDS,
            "materials_project_id": "Materials Project id (same as id)",
            "jarvis_id_candidates": "every JARVIS-DFT 3D id whose 'reference' is this Materials Project id",
        },
    },
    "uvvis": {
        "modality_name": "Ultraviolet-visible absorption spectroscopy",
        "ids": "id and jarvis_id are both the JARVIS-DFT 3D id.",
        "structure": {"field": "atoms", "format": JARVIS_ATOMS, "source": JARVIS_3D + ", joined by JARVIS id"},
        "pattern": {
            "kind": "binned spectrum",
            "quantity": "imaginary part of the dielectric function (xx component), TB-mBJ",
            "x_unit": "eV",
            "x_min": 0,
            "x_max": 15,
            "n_bins": 300,
            "broadening": "none recorded",
            "normalisation": "none; some spectra hold small negative values, and a few are zero everywhere",
            "stored_as": "list of 300 numbers, exactly as in the source",
        },
        "splits_source": "the public spectra file itself, which is divided into train, val and test",
        "paper_table": {"total": 7056, "train": 5644, "val": 705, "test": 707},
        "papers": [
            paper(
                "origin of the calculated data",
                "Computational screening of high-performance optoelectronic materials using OptB88vdW and TB-mBJ formalisms",
                "Choudhary, Zhang, Reid, Chowdhury, Van Nguyen, Trautt, Newrock, Congo, Tavazza",
                "Scientific Data 5, 180082 (2018)",
                "10.1038/sdata.2018.82",
                "choudhary2018optoelec",
            ),
        ],
        "lineage": [
            {"step": 1, "what": "TB-mBJ optical calculations of JARVIS-DFT give the frequency-dependent dielectric function.", "access": "public", "basis": "the 2018 paper"},
            {"step": 2, "what": "The JARVIS leaderboard benchmark file mbjdiel_dielectric.json.zip holds, for every material, 300 values of the imaginary part from 0 to 15 eV, already divided into train, val and test.", "where": "github.com/atomgptlab/jarvis_leaderboard, jarvis_leaderboard/benchmarks/AI/Spectra/", "access": "public", "basis": "file read by this script; the energy range comes from Kamal's notes"},
            {"step": 3, "what": "This script downloads that file and takes the structure of every material from the JARVIS-DFT 3D database.", "where": "figshare doi:10.6084/m9.figshare.6815699", "access": "public", "basis": "this script"},
        ],
        "non_public_inputs": [],
        "caveats": [
            "The spectra file is in a GitHub repository, which has no DOI.",
            "The energy range (0 to 15 eV) comes from Kamal's notes, not from the file, which holds only the 300 values.",
        ],
        "record_fields": COMMON_FIELDS,
    },
    "ins": {
        "modality_name": "Inelastic neutron scattering",
        "ids": "id and jarvis_id are both the JARVIS-DFT 3D id.",
        "structure": {"field": "atoms", "format": JARVIS_ATOMS, "source": "the INS file itself (compared with the JARVIS-DFT 3D database; see checks)"},
        "pattern": {
            "kind": "binned spectrum",
            "quantity": "phonon density of states, used as a stand-in for the INS spectrum",
            "x_unit": "cm^-1",
            "x_min": 0,
            "x_max": 1000,
            "n_bins": 200,
            "broadening": "not recorded",
            "normalisation": "none",
            "stored_as": "list of 200 numbers, exactly as in the source",
        },
        "splits_source": "Hugging Face atomgptlab/insgpt_dft_nosg",
        "paper_table": {"total": 14244, "train": 12819, "val": 712, "test": 713},
        "papers": [
            paper(
                "origin of the calculated data (finite-difference phonons of the elastic-constant workflow)",
                "Elastic properties of bulk and low-dimensional materials using van der Waals density functional",
                "Choudhary, Cheon, Reed, Tavazza",
                "Physical Review B 98, 014107 (2018)",
                "10.1103/PhysRevB.98.014107",
                "choudhary2018elastic",
            ),
            ALIGNN2,
        ],
        "lineage": [
            {"step": 1, "what": "The elastic-constant calculations of JARVIS-DFT give the phonon density of states at the zone centre.", "access": "public", "basis": "the 2018 paper"},
            {"step": 2, "what": "JARVIS publishes it as the field pdos_elast of the 'edos_pdos' database.", "where": "figshare doi:10.6084/m9.figshare.14745327", "access": "public", "basis": "Kamal's notes; not read by this script"},
            {"step": 3, "what": "Kamal Choudhary binned it into 200 bins from 0 to 1000 cm^-1 for 14,244 materials and wrote ins_elasticdb.json. The script that did this was not found.", "where": INS_ON_CLUSTER, "access": "cluster", "basis": "Kamal's notes, /data/kchoudh2/work/alignn2026/datasets_registry.md; file read by this script"},
            {"step": 4, "what": "This script reads that file and adds the split of every material.", "access": "cluster", "basis": "this script"},
        ],
        "non_public_inputs": [
            {"what": "the INS spectra (and the structures stored with them)", "where": INS_ON_CLUSTER, "why": "no public copy of these 14,244 spectra was found"},
        ],
        "caveats": [
            "NOT PUBLIC: the spectra are read from a file on the cluster. A copy is kept in cache/cluster_only/.",
            "Kamal's notes call these spectra a phonon-density-of-states stand-in for INS, not a neutron-weighted spectrum.",
            "The bin positions come from Kamal's notes, not from the file.",
        ],
        "record_fields": COMMON_FIELDS,
    },
    "edos": {
        "modality_name": "Electronic density of states",
        "ids": "id and jarvis_id are both the JARVIS-DFT 3D id.",
        "structure": {"field": "atoms", "format": JARVIS_ATOMS, "source": "the edos_pdos database itself"},
        "pattern": {
            "kind": "binned spectrum",
            "quantity": "electronic total density of states (spin-up), interpolated",
            "x_unit": "eV",
            "x_min": -5,
            "x_max": 10,
            "n_bins": 300,
            "broadening": "interpolated onto a uniform grid (as in the source)",
            "normalisation": "none",
            "stored_as": "list of 300 numbers, exactly as in the source",
        },
        "splits_source": "Hugging Face knc6/edosgpt_dft (train, val and test)",
        "paper_table": {"total": 55659, "train": None, "val": None, "test": None},
        "papers": [
            paper(
                "origin of the calculated data (high-throughput DFT electronic band structures)",
                "Convergence and machine learning predictions of Monkhorst-Pack k-points and plane-wave "
                "cut-off in high-throughput DFT calculations",
                "Choudhary, Garrity, Jiang, Pachter, Tavazza",
                "npj Computational Materials 6, 198 (2020)",
                "10.1038/s41524-020-00440-1",
                None,
            ),
            ALIGNN2,
        ],
        "lineage": [
            {"step": 1, "what": "High-throughput DFT calculations of JARVIS-DFT give the electronic band structure and density of states of every material.", "access": "public", "basis": "the 2020 paper"},
            {"step": 2, "what": "JARVIS publishes the interpolated spin-up total electronic DOS (300 bins, -5 to 10 eV) as the field edos_up of the 'edos_pdos' database.", "where": "figshare doi:10.6084/m9.figshare.14745327", "access": "public", "basis": "jarvis-tools database list"},
            {"step": 3, "what": "This script reads that database and adds the split of every material from the Hugging Face dataset.", "access": "public", "basis": "this script"},
        ],
        "non_public_inputs": [],
        "caveats": [
            "The energy range (-5 to 10 eV) comes from Kamal Choudhary's VLM build script, not from the database metadata.",
            "The Hugging Face dataset knc6/edosgpt_dft has 88,852 records, far more than the 55,659 in the JARVIS edos_pdos database. The discrepancy has not been investigated.",
        ],
        "record_fields": COMMON_FIELDS,
    },
    "nqr": {
        "modality_name": "Nuclear quadrupole resonance",
        "ids": "id and jarvis_id are both the JARVIS-DFT 3D id.",
        "structure": {"field": "atoms", "format": JARVIS_ATOMS, "source": JARVIS_3D + ", joined by JARVIS id"},
        "pattern": {
            "kind": "line list",
            "quantity": "NQR frequency of the main quadrupolar isotope of every site",
            "x_unit": "MHz",
            "stored_as": "list of {frequency_MHz, element}, sorted by frequency; at most the 20 highest lines; no intensities",
            "formula": "coupling constant C_Q = e Q V_zz / h; frequency = |C_Q| sqrt(1 + eta^2 / 3); lines below 0.01 MHz are dropped",
            "isotope_table": {element: {"spin": spin, "quadrupole_moment_barn": moment} for element, (spin, moment) in NQR_ISOTOPES.items()},
        },
        "splits_source": "Hugging Face atomgptlab/nqrgpt_dft_nosg",
        "paper_table": {"total": 10962, "train": 9865, "val": 548, "test": 549},
        "papers": [
            paper(
                "origin of the calculated data",
                "Density functional theory-based electric field gradient database",
                "Choudhary, Ansari, Mazin, Sauer",
                "Scientific Data 7, 362 (2020)",
                "10.1038/s41597-020-00707-8",
                "choudhary2020efg",
            ),
        ],
        "lineage": [
            {"step": 1, "what": "JARVIS-DFT calculations give the electric field gradient tensor at every site.", "access": "public", "basis": "the 2020 paper"},
            {"step": 2, "what": "The tensors are published as the field 'efg' of the JARVIS-DFT 3D database.", "where": "figshare doi:10.6084/m9.figshare.6815699", "access": "public", "basis": "file read by this script"},
            {"step": 3, "what": "This script computes the NQR lines from those tensors, with the formulas and isotope table of Kamal Choudhary's build_nqr_data.py.", "where": "paper/figures/scripts/build_nqr_data.py (copy of the original)", "access": "public", "basis": "this script"},
            {"step": 4, "what": "The list of materials and their splits come from the training set, whose prompts hold the same lines rounded to 0.1 MHz. This script counts the materials whose computed lines differ from the prompt.", "where": "Hugging Face atomgptlab/nqrgpt_dft_nosg", "access": "public", "basis": "this script"},
        ],
        "non_public_inputs": [],
        "caveats": [
            "The lines are computed by this script, not downloaded. See checks for how many materials disagree with the training prompts.",
            "The signal has no intensities.",
        ],
        "record_fields": COMMON_FIELDS,
    },
    "xrd": {
        "modality_name": "X-ray diffraction",
        "ids": "id and jarvis_id are both the JARVIS-DFT 3D id.",
        "structure": {"field": "atoms", "format": JARVIS_ATOMS, "source": JARVIS_3D + ", joined by JARVIS id"},
        "pattern": {
            "kind": "powder diffraction pattern",
            "quantity": "relative intensity",
            "x_unit": "degrees 2-theta",
            "x_min": 0.0,
            "x_max": 89.7,
            "x_step": 0.3,
            "n_bins": 300,
            "wavelength_angstrom": 1.54184,
            "broadening": "none: every peak is put into the nearest grid point",
            "normalisation": "largest value of every pattern is 1",
            "stored_as": "list of 300 numbers rounded to 4 decimals; null if the simulation failed",
        },
        "splits_source": "Hugging Face atomgptlab/diffractgpt-vlm (train and val). in_test_set marks the 1,000 materials of Kamal Choudhary's test set, which all lie inside val.",
        "paper_table": {"total": 82526, "train": 73374, "val": 8152, "test": 1000},
        "papers": [
            paper(
                "describes the method and the models trained on this kind of data",
                "DiffractGPT: Atomic Structure Determination from X-ray Diffraction Patterns Using a Generative Pretrained Transformer",
                "Choudhary",
                "The Journal of Physical Chemistry Letters 16, 2110-2119 (2025)",
                "10.1021/acs.jpclett.4c03137",
                "choudhary2025diffractgpt",
            ),
        ],
        "lineage": [
            {"step": 1, "what": "The list of materials is the train and val splits of the public DiffractGPT image set. That set holds rendered pattern images, not numbers.", "where": "Hugging Face atomgptlab/diffractgpt-vlm", "access": "public", "basis": "ids read by this script"},
            {"step": 2, "what": "The 1,000 test materials are the ids of Kamal Choudhary's XRD prediction file.", "where": XRD_TEST_ON_CLUSTER, "access": "cluster", "basis": "file read by this script"},
            {"step": 3, "what": "The structure of every material comes from the JARVIS-DFT 3D database.", "where": "figshare doi:10.6084/m9.figshare.6815699", "access": "public", "basis": "file read by this script"},
            {"step": 4, "what": "This script simulates every pattern with jarvis-tools (jarvis.analysis.diffraction.xrd.XRD, Cu K-alpha, 0 to 90 degrees) and puts the peaks on a 0.3 degree grid, the same steps as smooth_xrd in atomgpt/inverse_models/utils.py.", "access": "public", "basis": "this script"},
        ],
        "non_public_inputs": [
            {"what": "which 1,000 materials form the test set (field in_test_set)", "where": XRD_TEST_ON_CLUSTER, "why": "the public set holds only train and val"},
        ],
        "caveats": [
            "NOT PUBLIC: the list of test materials is read from a file on the cluster. A copy is kept in cache/cluster_only/.",
            "The patterns are simulated by this script. The public set holds only images, so the numbers could not be compared with what the models were trained on. The scripts that made the training data are in a closed folder.",
            "The 1,000 test materials are inside the val split, so the number of distinct materials is the train plus val count, not the total of the paper's table.",
            "The DiffractGPT paper describes a 0.5 degree grid; this file uses 0.3 degrees, the current default of the code.",
            "This is not the set the Qwen3 size ladder of this repository was trained on (atomgptlab/diffractgpt_jarvis_dft); the two sets share only part of their materials.",
        ],
        "record_fields": {**COMMON_FIELDS, "in_test_set": "true for the 1,000 materials of Kamal Choudhary's XRD test set"},
    },
    "stem": {
        "modality_name": "Scanning transmission electron microscopy",
        "ids": "id is the id of the image in the Hugging Face set (C2DB id, supercell, Miller index). c2db_id is the id in the C2DB database. These are two-dimensional materials of C2DB, not JARVIS-DFT entries, so jarvis_id is always null.",
        "structure": {"field": "atoms", "format": JARVIS_ATOMS, "source": "C2DB database (jarvis-tools data('c2db'), doi:10.6084/m9.figshare.14812038), joined by C2DB id; numbers rounded to 4 decimals"},
        "pattern": {
            "kind": "image",
            "quantity": "simulated STEM image",
            "stored_as": "PNG file encoded as base64 text; decode with base64.b64decode and open with PIL",
        },
        "splits_source": "Hugging Face knc6/microscopygpt-c2db-stem (train and test)",
        "paper_table": {"total": 3507, "train": 3155, "val": None, "test": 352},
        "papers": [
            paper(
                "describes the image-to-structure task and the model",
                "MicroscopyGPT: Generating Atomic-Structure Captions from Microscopy Images of 2D Materials with "
                "Vision-Language Transformers",
                "Choudhary",
                "The Journal of Physical Chemistry Letters 16, 7028-7035 (2025)",
                "10.1021/acs.jpclett.5c01257",
                "choudhary_microscopygpt_2025",
            ),
            paper(
                "tool that simulates the STEM images",
                "AtomVision: A Machine Vision Library for Atomistic Images",
                "Choudhary, Gurunathan, DeCost, Biacchi",
                "Journal of Chemical Information and Modeling 63, 1708 (2023)",
                "10.1021/acs.jcim.2c01533",
                "choudhary2023atomvision",
            ),
            paper(
                "origin of the crystal structures (C2DB)",
                "The Computational 2D Materials Database: high-throughput modeling and discovery of atomically thin crystals",
                "Haastrup et al.",
                "2D Materials 5, 042002 (2018)",
                "10.1088/2053-1583/aacfc1",
                None,
            ),
        ],
        "lineage": [
            {"step": 1, "what": "The structures are those of the C2DB database of two-dimensional materials, as redistributed by JARVIS (c2db_atoms.json).", "where": "figshare doi:10.6084/m9.figshare.14812038", "access": "public", "basis": "file read by this script"},
            {"step": 2, "what": "Kamal Choudhary's build_c2db_stem.py simulated one STEM image per material (1x1x1 cell, (0 0 1) surface) and wrote the structure as rounded text.", "where": "/data/kchoudh2/microscopygpt (closed folder)", "access": "closed", "basis": "Kamal's README, /data/kchoudh2/work/spectragpt/text_only/with_spg/repro/README.md"},
            {"step": 3, "what": "The images and the text are published as a Hugging Face dataset with a train and a test split.", "where": "Hugging Face knc6/microscopygpt-c2db-stem", "access": "public", "basis": "dataset read by this script"},
            {"step": 4, "what": "This script takes the images from that dataset and the structures from the C2DB file, matched by C2DB id.", "access": "public", "basis": "this script"},
        ],
        "non_public_inputs": [],
        "caveats": [
            "The images are in a Hugging Face dataset under a personal account, which has no DOI.",
            "The structure in atoms comes from the C2DB database, rounded to 4 decimals. The model was trained on the text in training_answer, which is rounded to 2 or 3 decimals and lists the atoms in a different order.",
            "No JARVIS ids: C2DB is a separate database.",
        ],
        "record_fields": {
            **COMMON_FIELDS,
            "c2db_id": "id of the material in the C2DB database",
            "view": "supercell and Miller index of the surface shown in the image, taken from the id",
            "training_answer": "the structure text the model was trained to write for this image",
            "pattern": "the image: a PNG file as base64 text",
        },
    },
}


# ---------------------------------------------------------------------------
# Reading, downloading and caching.
# ---------------------------------------------------------------------------


def read_json(path):
    return json.loads(Path(path).read_text())


def read_zipped_json(path):
    """Read the JSON file inside a zip archive."""
    with zipfile.ZipFile(path) as archive:
        name = [name for name in archive.namelist() if name.endswith(".json")][0]
        return json.loads(archive.read(name))


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        for block in iter(lambda: file.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def describe_file(path, where, access):
    """What the metadata says about one file that was read."""
    return {"file": Path(path).name, "from": where, "access": access, "bytes": os.path.getsize(path), "sha256": sha256(path)}


def download(url, name):
    """Download a public file into cache/downloads once, and return its path."""
    path = CACHE / "downloads" / name
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        print(f"downloading {url}", flush=True)
        response = requests.get(url, stream=True, timeout=600)
        response.raise_for_status()
        unfinished = path.with_name(name + ".part")
        with open(unfinished, "wb") as file:
            for block in response.iter_content(1 << 20):
                file.write(block)
        unfinished.rename(path)  # only a complete download gets the final name
    return path


def cluster_copy(path):
    """Copy a file that exists only on the cluster into cache/cluster_only once, and return the copy."""
    copy = CACHE / "cluster_only" / Path(path).name
    if not copy.exists():
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, copy)
    return copy


@lru_cache(maxsize=None)
def jarvis_3d():
    """The JARVIS-DFT 3D database as {JARVIS id: {atoms, efg, reference}}. jarvis-tools caches the download."""
    return {
        entry["jid"]: {"atoms": entry["atoms"], "efg": entry.get("efg"), "reference": entry.get("reference")}
        for entry in data("dft_3d")
    }


@lru_cache(maxsize=None)
def describe_jarvis_file(database):
    """Describe the file that jarvis-tools downloaded for one of its databases."""
    url, file_name = get_db_info()[database][:2]
    return describe_file(Path(get_cache_dir("jarvis_data")) / (file_name + ".zip"), url, "public")


@lru_cache(maxsize=None)
def hugging_face(repository):
    """A public Hugging Face dataset, downloaded into cache/hugging_face once."""
    return load_dataset(repository, cache_dir=str(CACHE / "hugging_face"))


def describe_hugging_face(repository):
    try:
        revision = HfApi().dataset_info(repository).sha
    except Exception:
        revision = "not recorded: Hugging Face could not be reached"
    return {"file": repository, "from": f"https://huggingface.co/datasets/{repository}", "access": "public", "revision": revision}


def split_of_each_id(repository):
    """{material id: train, val or test} of a Hugging Face dataset. An id in two splits keeps the first."""
    splits = {}
    for name, rows in hugging_face(repository).items():
        for material_id in rows["id"]:
            splits.setdefault(material_id, SPLIT_NAMES[name])
    return splits


def formula_of(atoms):
    return Atoms.from_dict(atoms).composition.reduced_formula


def same_structure(first, second):
    return all(first[key] == second[key] for key in ["lattice_mat", "coords", "elements"])


def jarvis_number(jarvis_id):
    return int(jarvis_id.split("-")[1])


# ---------------------------------------------------------------------------
# One function per dataset. Each returns (records, files read, checks).
# ---------------------------------------------------------------------------


def build_ir(limit, workers):
    archive = download(IR_URL, "ir_id_prop.json.zip")
    source = read_zipped_json(archive)  # list of {jid, atoms, target}
    splits = split_of_each_id("atomgptlab/irgpt_dft_nosg")

    records = []
    for entry in source[:limit]:
        records.append({
            "id": entry["jid"],
            "jarvis_id": entry["jid"],
            "formula": formula_of(entry["atoms"]),
            "split": splits.get(entry["jid"]),
            "atoms": entry["atoms"],
            "pattern": entry["target"],
        })

    if os.access(IR_ON_CLUSTER, os.R_OK):
        same = "identical" if read_json(IR_ON_CLUSTER) == source else "DIFFERENT"
    else:
        same = "not checked: the cluster copy is not readable"
    files = [describe_file(archive, IR_URL, "public"), describe_hugging_face("atomgptlab/irgpt_dft_nosg")]
    checks = {
        "public_file_compared_with_cluster_copy": {"cluster_copy": IR_ON_CLUSTER, "result": same},
        "n_split_ids_missing_from_the_source": len(set(splits) - {entry["jid"] for entry in source}),
    }
    return records, files, checks


def choose_jarvis_id(atoms, candidates):
    """Pick the JARVIS entry of a Materials Project structure.

    One candidate: take it. Several: take the first with the same formula and number of atoms.
    """
    if len(candidates) == 1:
        return candidates[0]
    structure = Atoms.from_dict(atoms)
    for candidate in candidates:
        other = Atoms.from_dict(jarvis_3d()[candidate]["atoms"])
        same_formula = other.composition.reduced_formula == structure.composition.reduced_formula
        if same_formula and other.num_atoms == structure.num_atoms:
            return candidate
    return None


def build_raman(limit, workers):
    archive = download(RAMAN_URL, "raman_id_prop.json.zip")
    source = read_zipped_json(archive)  # list of {jid (a Materials Project id), atoms, target}
    splits = split_of_each_id("atomgptlab/ramangpt_dft_nosg")

    # Every JARVIS entry names the Materials Project id it came from in its "reference" field.
    jarvis_ids_of = {}
    for jarvis_id, entry in jarvis_3d().items():
        jarvis_ids_of.setdefault(entry["reference"], []).append(jarvis_id)

    records = []
    for entry in source[:limit]:
        candidates = sorted(jarvis_ids_of.get(entry["jid"], []), key=jarvis_number)
        records.append({
            "id": entry["jid"],
            "jarvis_id": choose_jarvis_id(entry["atoms"], candidates),
            "materials_project_id": entry["jid"],
            "jarvis_id_candidates": candidates,
            "formula": formula_of(entry["atoms"]),
            "split": splits.get(entry["jid"]),
            "atoms": entry["atoms"],
            "pattern": entry["target"],
        })

    if os.access(RAMAN_ON_CLUSTER, os.R_OK):
        same = "identical" if read_json(RAMAN_ON_CLUSTER) == source else "DIFFERENT"
    else:
        same = "not checked: the cluster copy is not readable"
    files = [
        describe_file(archive, RAMAN_URL, "public"),
        describe_jarvis_file("dft_3d"),
        describe_hugging_face("atomgptlab/ramangpt_dft_nosg"),
    ]
    checks = {
        "public_file_compared_with_cluster_copy": {"cluster_copy": RAMAN_ON_CLUSTER, "result": same},
        "n_split_ids_missing_from_the_source": len(set(splits) - {entry["jid"] for entry in source}),
        "n_with_one_jarvis_candidate": sum(len(record["jarvis_id_candidates"]) == 1 for record in records),
        "n_with_several_jarvis_candidates": sum(len(record["jarvis_id_candidates"]) > 1 for record in records),
        "n_with_no_jarvis_candidate": sum(len(record["jarvis_id_candidates"]) == 0 for record in records),
    }
    return records, files, checks


def build_uvvis(limit, workers):
    archive = download(UVVIS_URL, "mbjdiel_dielectric.json.zip")
    source = read_zipped_json(archive)  # {train: {JARVIS id: "value;value;..."}, val: {...}, test: {...}}
    materials = [(jarvis_id, split, text) for split in ["train", "val", "test"] for jarvis_id, text in source[split].items()]

    records = []
    for jarvis_id, split, text in materials[:limit]:
        atoms = jarvis_3d()[jarvis_id]["atoms"]
        records.append({
            "id": jarvis_id,
            "jarvis_id": jarvis_id,
            "formula": formula_of(atoms),
            "split": split,
            "atoms": atoms,
            "pattern": [float(value) for value in text.split(";")],
        })

    if os.access(UVVIS_ON_CLUSTER, os.R_OK):
        on_cluster = {entry["jid"]: entry for entry in read_json(UVVIS_ON_CLUSTER)}
        same_spectra = all(record["id"] in on_cluster and on_cluster[record["id"]]["target"] == record["pattern"] for record in records)
        same_structures = all(record["id"] in on_cluster and same_structure(on_cluster[record["id"]]["atoms"], record["atoms"]) for record in records)
        same_materials = limit is not None or len(on_cluster) == len(records)
        same = "identical" if same_spectra and same_structures and same_materials else "DIFFERENT"
    else:
        same = "not checked: the cluster copy is not readable"

    training_splits = split_of_each_id("atomgptlab/uvvisgpt_dft_nosg")
    files = [
        describe_file(archive, UVVIS_URL, "public"),
        describe_jarvis_file("dft_3d"),
        describe_hugging_face("atomgptlab/uvvisgpt_dft_nosg"),
    ]
    checks = {
        "public_data_compared_with_cluster_copy": {"cluster_copy": UVVIS_ON_CLUSTER, "result": same, "compared": "spectra, lattice, coordinates and elements"},
        "n_whose_split_differs_from_the_training_set": sum(training_splits.get(record["id"]) != record["split"] for record in records),
    }
    return records, files, checks


def build_ins(limit, workers):
    copy = cluster_copy(INS_ON_CLUSTER)
    source = read_json(copy)  # list of {jid, atoms, ins_dos}
    splits = split_of_each_id("atomgptlab/insgpt_dft_nosg")

    records = []
    for entry in source[:limit]:
        records.append({
            "id": entry["jid"],
            "jarvis_id": entry["jid"],
            "formula": formula_of(entry["atoms"]),
            "split": splits.get(entry["jid"]),
            "atoms": entry["atoms"],
            "pattern": entry["ins_dos"],
        })

    public = jarvis_3d()
    files = [
        describe_file(copy, INS_ON_CLUSTER, "cluster"),
        describe_jarvis_file("dft_3d"),
        describe_hugging_face("atomgptlab/insgpt_dft_nosg"),
    ]
    checks = {
        "n_split_ids_missing_from_the_source": len(set(splits) - {entry["jid"] for entry in source}),
        "n_structures_identical_to_public_jarvis_3d": sum(
            record["id"] in public and same_structure(public[record["id"]]["atoms"], record["atoms"]) for record in records
        ),
    }
    return records, files, checks


def build_edos(limit, workers):
    source = data("edos_pdos")  # list of {jid, atoms, edos_up, pdos_elast}
    splits = split_of_each_id("knc6/edosgpt_dft")

    records = []
    for entry in source[:limit]:
        records.append({
            "id": entry["jid"],
            "jarvis_id": entry["jid"],
            "formula": formula_of(entry["atoms"]),
            "split": splits.get(entry["jid"]),
            "atoms": entry["atoms"],
            "pattern": entry["edos_up"],
        })

    files = [describe_jarvis_file("edos_pdos"), describe_hugging_face("knc6/edosgpt_dft")]
    checks = {
        "n_split_ids_missing_from_the_source": len(set(splits) - {entry["jid"] for entry in source}),
        "n_hf_split_records": len(splits),
    }
    return records, files, checks


def nqr_lines(efg):
    """NQR lines [(element, frequency in MHz)] from the electric field gradient tensors of one material.

    efg is a list with one row per site: [element, site label, 9 tensor components].
    Same steps as paper/figures/scripts/build_nqr_data.py.
    """
    if not isinstance(efg, list):
        return []
    lines = []
    for site in efg:
        element = site[0]
        if element not in NQR_ISOTOPES:
            continue
        spin, moment = NQR_ISOTOPES[element]
        if spin < 1 or moment == 0:
            continue
        try:
            tensor = np.array([float(component) for component in site[2:11]]).reshape(3, 3)
        except ValueError:
            continue
        eigenvalues = np.linalg.eigvalsh((tensor + tensor.T) / 2)
        v_xx, v_yy, v_zz = eigenvalues[np.argsort(np.abs(eigenvalues))]  # |V_xx| <= |V_yy| <= |V_zz|
        asymmetry = min(abs((v_xx - v_yy) / v_zz), 1.0) if abs(v_zz) > 1e-6 else 0.0
        frequency = abs(NQR_PREFACTOR * moment * v_zz) * np.sqrt(1 + asymmetry**2 / 3)
        if frequency > 0.01:
            lines.append((element, float(frequency)))
    lines.sort(key=lambda line: -line[1])
    lines = lines[:20]  # the 20 highest lines
    lines.sort(key=lambda line: line[1])
    return lines


def build_nqr(limit, workers):
    repository = "atomgptlab/nqrgpt_dft_nosg"
    splits, prompts = {}, {}
    for name, rows in hugging_face(repository).items():
        for row in rows:
            splits[row["id"]] = SPLIT_NAMES[name]
            prompts[row["id"]] = row["input"]

    records, not_in_jarvis, differ_from_prompt = [], [], []
    for jarvis_id in list(splits)[:limit]:
        if jarvis_id not in jarvis_3d():
            not_in_jarvis.append(jarvis_id)
            continue
        entry = jarvis_3d()[jarvis_id]
        lines = nqr_lines(entry["efg"])

        # The training prompt holds the same lines as text, for example "148.3 MHz (Cu)".
        in_prompt = re.findall(r"([\d.]+) MHz \(([A-Za-z]+)\)", prompts[jarvis_id])
        computed = [(f"{frequency:.1f}", element) for element, frequency in lines]
        if in_prompt != computed:
            differ_from_prompt.append(jarvis_id)

        records.append({
            "id": jarvis_id,
            "jarvis_id": jarvis_id,
            "formula": formula_of(entry["atoms"]),
            "split": splits[jarvis_id],
            "atoms": entry["atoms"],
            "pattern": [{"frequency_MHz": frequency, "element": element} for element, frequency in lines],
        })

    files = [describe_jarvis_file("dft_3d"), describe_hugging_face(repository)]
    checks = {
        "n_ids_not_in_jarvis_3d": len(not_in_jarvis),
        "ids_not_in_jarvis_3d": not_in_jarvis,
        "n_whose_lines_differ_from_the_training_prompt": len(differ_from_prompt),
        "ids_whose_lines_differ_from_the_training_prompt": differ_from_prompt,
    }
    return records, files, checks


def simulate_xrd(atoms):
    """Simulated XRD pattern of one structure on XRD_GRID, or None if the simulation fails.

    Same steps as smooth_xrd in atomgpt/inverse_models/utils.py.
    """
    try:
        angles, _, intensities = XRD(thetas=[0, 90]).simulate(atoms=Atoms.from_dict(atoms))
        pattern = np.zeros(len(XRD_GRID))
        for angle, intensity in zip(angles, intensities):
            pattern[np.abs(XRD_GRID - angle).argmin()] = intensity  # nearest grid point
        if pattern.max() <= 0:
            return None
        return np.round(pattern / pattern.max(), 4).tolist()
    except Exception:
        return None


def xrd_patterns(ids, workers):
    """{JARVIS id: pattern} for all ids. Reads cache/xrd_patterns, simulates what is missing, and saves it there."""
    folder = CACHE / "xrd_patterns"
    folder.mkdir(parents=True, exist_ok=True)
    patterns = {}
    for file in sorted(folder.glob("*.json")):
        patterns.update(read_json(file))

    to_do = [jarvis_id for jarvis_id in ids if jarvis_id not in patterns]
    print(f"xrd: {len(ids) - len(to_do)} patterns found in the cache, {len(to_do)} to simulate on {workers} CPUs", flush=True)
    if to_do:
        with multiprocessing.Pool(workers) as pool:
            for start in range(0, len(to_do), 1000):  # one cache file per 1,000 materials
                chunk = to_do[start : start + 1000]
                structures = [jarvis_3d()[jarvis_id]["atoms"] for jarvis_id in chunk]
                new = dict(zip(chunk, pool.imap(simulate_xrd, structures, chunksize=4)))
                unfinished = folder / f"{chunk[0]}_and_{len(chunk) - 1}_more.part"
                unfinished.write_text(json.dumps(new))
                unfinished.rename(unfinished.with_suffix(".json"))
                patterns.update(new)
                print(f"xrd: simulated {start + len(chunk)} of {len(to_do)}", flush=True)
    return patterns


def build_xrd(limit, workers):
    repository = "atomgptlab/diffractgpt-vlm"
    splits = split_of_each_id(repository)
    n_rows = sum(len(rows) for rows in hugging_face(repository).values())

    # The test materials are the ids of Kamal's prediction file (columns id, target, prediction).
    test_copy = cluster_copy(XRD_TEST_ON_CLUSTER)
    with zipfile.ZipFile(test_copy) as archive:
        text = archive.read(archive.namelist()[0]).decode()
    test_ids = {row["id"] for row in csv.DictReader(io.StringIO(text))}

    ids = list(splits)[:limit]
    not_in_jarvis = [jarvis_id for jarvis_id in ids if jarvis_id not in jarvis_3d()]
    ids = [jarvis_id for jarvis_id in ids if jarvis_id in jarvis_3d()]
    patterns = xrd_patterns(ids, workers)

    records = []
    for jarvis_id in ids:
        atoms = jarvis_3d()[jarvis_id]["atoms"]
        records.append({
            "id": jarvis_id,
            "jarvis_id": jarvis_id,
            "formula": formula_of(atoms),
            "split": splits[jarvis_id],
            "in_test_set": jarvis_id in test_ids,
            "atoms": atoms,
            "pattern": patterns[jarvis_id],
        })

    files = [
        describe_hugging_face(repository),
        describe_file(test_copy, XRD_TEST_ON_CLUSTER, "cluster"),
        describe_jarvis_file("dft_3d"),
    ]
    checks = {
        "n_rows_in_the_hugging_face_set": n_rows,
        "n_distinct_ids_in_the_hugging_face_set": len(splits),
        "n_ids_not_in_jarvis_3d": len(not_in_jarvis),
        "ids_not_in_jarvis_3d": not_in_jarvis,
        "n_test_ids_in_the_cluster_file": len(test_ids),
        "n_test_ids_not_in_train_or_val": len(test_ids - set(splits)),
        "n_in_test_set": sum(record["in_test_set"] for record in records),
        "n_failed_simulations": sum(record["pattern"] is None for record in records),
        "ids_of_failed_simulations": [record["id"] for record in records if record["pattern"] is None],
    }
    return records, files, checks


def round_atoms(atoms, decimals):
    """Copy of an Atoms dictionary with its lattice, coordinates, lengths and angles rounded."""
    rounded = dict(atoms)
    for key in ["lattice_mat", "coords", "abc", "angles"]:
        rounded[key] = (np.round(np.array(atoms[key], dtype=float), decimals) + 0.0).tolist()  # + 0.0 turns -0.0 into 0.0
    return rounded


def build_stem(limit, workers):
    repository = "knc6/microscopygpt-c2db-stem"
    c2db = {entry["id"]: entry["atoms"] for entry in data("c2db")}

    records, image_shapes = [], Counter()
    for name, rows in hugging_face(repository).items():
        for row in rows:
            if limit is not None and len(records) == limit:
                break
            # An image id looks like MoSSe-de7ac5fc6945_1x1x1_001: C2DB id, supercell, Miller index.
            c2db_id, supercell, miller_index = row["id"].rsplit("_", 2)
            atoms = round_atoms(c2db[c2db_id], 4) if c2db_id in c2db else None

            image = row["image"]
            image_shapes[f"{image.width}x{image.height} {image.mode}"] += 1
            png = io.BytesIO()
            image.save(png, format="PNG")

            records.append({
                "id": row["id"],
                "jarvis_id": None,
                "c2db_id": c2db_id,
                "formula": formula_of(atoms) if atoms else None,
                "split": SPLIT_NAMES[name],
                "view": {"supercell": supercell, "miller_index": miller_index},
                "atoms": atoms,
                "pattern": base64.b64encode(png.getvalue()).decode(),
                "training_answer": row["answer"],
            })

    files = [describe_hugging_face(repository), describe_jarvis_file("c2db")]
    checks = {
        "image_shapes": dict(image_shapes),
        "n_without_c2db_structure": sum(record["atoms"] is None for record in records),
        "ids_without_c2db_structure": [record["id"] for record in records if record["atoms"] is None],
        "n_distinct_c2db_ids": len({record["c2db_id"] for record in records}),
    }
    return records, files, checks


BUILDERS = {
    "ir": build_ir,
    "uvvis": build_uvvis,
    "ins": build_ins,
    "edos": build_edos,
    "raman": build_raman,
    "nqr": build_nqr,
    "stem": build_stem,
    "xrd": build_xrd,  # last: it is the slow one
}


# ---------------------------------------------------------------------------
# Putting a dataset file together.
# ---------------------------------------------------------------------------


def make_metadata(modality, records, files, checks, limit):
    static = STATIC[modality]
    git_commit = subprocess.run(["git", "-C", str(HERE), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    list_patterns = [record["pattern"] for record in records if isinstance(record["pattern"], list)]
    return {
        "modality": modality,
        "modality_name": static["modality_name"],
        "schema_version": "1.0",
        "created": str(date.today()),
        "built_by": {
            "script": "datasets/crystal_pattern_pairs/make_crystal_pattern_pairs.py",
            "script_sha256": sha256(__file__),
            "git_commit_of_the_repository": git_commit,
            "host": socket.gethostname(),
            "jarvis_tools_version": version("jarvis-tools"),
            "limit": limit,
        },
        "n_records": len(records),
        "ids": static["ids"],
        "structure": static["structure"],
        "pattern": static["pattern"],
        "splits": {
            "source": static["splits_source"],
            "counts": dict(Counter(record["split"] or "none" for record in records)),
        },
        "papers": static["papers"],
        "provenance": {
            "lineage": static["lineage"],
            "files_read": files,
            "non_public_inputs": static["non_public_inputs"],
        },
        "checks": {
            "sizes_in_the_paper_table": static["paper_table"],
            "ids_are_unique": len({record["id"] for record in records}) == len(records),
            "n_with_jarvis_id": sum(record["jarvis_id"] is not None for record in records),
            "n_without_structure": sum(record["atoms"] is None for record in records),
            "n_without_pattern": sum(record["pattern"] is None for record in records),
            "pattern_lengths": dict(sorted(Counter(len(pattern) for pattern in list_patterns).items())),
            **checks,
        },
        "caveats": static["caveats"],
        "record_fields": static["record_fields"],
    }


def write_dataset(path, metadata, records):
    """Write {"metadata": ..., "records": [...]} with one record per line."""
    unfinished = path.with_name(path.name + ".part")
    with open(unfinished, "w") as file:
        file.write('{\n"metadata": ' + json.dumps(metadata, indent=2) + ',\n"records": [\n')
        for number, record in enumerate(records):
            file.write(json.dumps(record) + (",\n" if number < len(records) - 1 else "\n"))
        file.write("]\n}\n")
    unfinished.rename(path)  # only a complete file gets the final name


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build the crystal-pattern pair datasets.")
    parser.add_argument("modalities", nargs="*", help=f"which datasets to build: {' '.join(BUILDERS)} (default: all seven)")
    parser.add_argument("--limit", type=int, help="trial run: only this many records per dataset, written to trial/")
    parser.add_argument("--workers", type=int, default=int(os.environ.get("SLURM_CPUS_PER_TASK", 4)), help="CPUs for the XRD simulation")
    parser.add_argument("--force", action="store_true", help="rebuild a dataset even if its file exists")
    arguments = parser.parse_args()
    unknown = [modality for modality in arguments.modalities if modality not in BUILDERS]
    if unknown:
        parser.error(f"unknown dataset: {' '.join(unknown)}. Choose from: {' '.join(BUILDERS)}")

    out = HERE / "trial" if arguments.limit else HERE
    out.mkdir(exist_ok=True)
    failed = []
    for modality in arguments.modalities or list(BUILDERS):
        path = out / f"{modality}.json"
        if path.exists() and not arguments.force:
            print(f"{modality}: {path} exists, skipped (use --force to rebuild)", flush=True)
            continue
        print(f"{modality}: building", flush=True)
        try:
            records, files, checks = BUILDERS[modality](arguments.limit, arguments.workers)
            write_dataset(path, make_metadata(modality, records, files, checks, arguments.limit), records)
            print(f"{modality}: wrote {len(records)} records to {path}", flush=True)
        except Exception:
            traceback.print_exc()
            failed.append(modality)
            print(f"{modality}: FAILED, see the error above; the other datasets continue", flush=True)

    if failed:
        raise SystemExit(f"failed: {', '.join(failed)}. Fix the cause and run again; finished datasets are skipped.")
