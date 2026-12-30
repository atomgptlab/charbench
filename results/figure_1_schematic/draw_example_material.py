"""Work out the drawing and the powder XRD pattern of the example material of Figure 1, Pa3Hg.

    /path/to/envs/crystal-drawings/bin/python draw_example_material.py

Panel A of Figure 1 follows one material through the benchmark. The material is written below
exactly as the figure prints it in stage 4: a cubic cell of 4.64 angstrom with mercury on the
corners and protactinium on the faces. Run this script once, and then make_figure_1.py.

Writes  example_material.json   the cell and the atoms, the space group, the peaks of the XRD
                                pattern, and the vector shapes of the ball-and-stick drawing

This script needs ase and pymatgen (like ../crystal_drawings/vector_crystal.py).
make_figure_1.py needs only numpy and matplotlib. Nothing here is random.
"""
import json
import sys
from pathlib import Path

from ase import Atoms
from pymatgen.analysis.diffraction.xrd import XRDCalculator
from pymatgen.io.ase import AseAtomsAdaptor
from pymatgen.symmetry.analyzer import SpacegroupAnalyzer

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "crystal_drawings"))
from vector_crystal import crystal_shapes  # noqa: E402

FORMULA = "Pa3Hg"
LATTICE_LENGTHS = [4.64, 4.64, 4.64]     # angstrom
LATTICE_ANGLES = [90, 90, 90]            # degrees
ATOMS = [                                # element and fractional coordinates
    ["Pa", 0.0, 0.5, 0.5],
    ["Pa", 0.5, 0.0, 0.5],
    ["Pa", 0.5, 0.5, 0.0],
    ["Hg", 0.0, 0.0, 0.0],
]
TWO_THETA_RANGE = (0, 90)                # degrees, the range of the XRD dataset

atoms = Atoms([atom[0] for atom in ATOMS], scaled_positions=[atom[1:] for atom in ATOMS],
              cell=LATTICE_LENGTHS + LATTICE_ANGLES, pbc=True)
structure = AseAtomsAdaptor.get_structure(atoms)
space_group = SpacegroupAnalyzer(structure, symprec=0.05).get_space_group_number()

# The powder pattern for copper K-alpha radiation: the position of every peak and its height (largest = 1).
pattern = XRDCalculator(wavelength="CuKa").get_pattern(structure, two_theta_range=TWO_THETA_RANGE)
peaks = [[round(float(angle), 4), round(float(height) / 100, 4)] for angle, height in zip(pattern.x, pattern.y)]

material = {
    "formula": FORMULA,
    "space_group": space_group,
    "lattice_lengths": LATTICE_LENGTHS,
    "lattice_angles": LATTICE_ANGLES,
    "atoms": ATOMS,
    "xrd_peaks": peaks,
    "xrd_peaks_note": "two-theta in degrees for copper K-alpha radiation, height divided by the largest height",
    "drawing": crystal_shapes(atoms),
}
(HERE / "example_material.json").write_text(json.dumps(material))
print(FORMULA, "space group", space_group)
print("XRD peaks:", peaks)
