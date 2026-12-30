"""Draw the crystal structure of the example material of every modality of Figure 2 as vector graphics.

    /data/ccamp104/envs/crystal-drawings/bin/python draw_example_structures.py

Run make_figure_2.py once before this script (it writes figure_2_data.json, which names the
example material of every modality) and once after it (it puts the drawings into the third row).

Reads   figure_2_data.json                                      the id of every example material
        ../../datasets/crystal_pattern_pairs/<modality>.json    the structure of that material
Writes  example_structures/<modality>.json                      the vector shapes of one drawing (spheres, bonds, outline)
        example_structures/<modality>.svg                       the same drawing as an SVG file
        example_structures.json                                 formula and element colours of each
"""
import json
import sys
from pathlib import Path

from ase import Atoms

HERE = Path(__file__).resolve().parent
DATASETS = HERE.parent.parent / "datasets" / "crystal_pattern_pairs"
sys.path.insert(0, str(HERE.parent / "crystal_drawings"))
from vector_crystal import crystal_shapes, save_svg  # noqa: E402


def to_ase(jarvis_atoms):
    """A jarvis-tools Atoms dictionary as an ASE Atoms object."""
    if jarvis_atoms["cartesian"]:
        return Atoms(jarvis_atoms["elements"], positions=jarvis_atoms["coords"], cell=jarvis_atoms["lattice_mat"], pbc=True)
    return Atoms(jarvis_atoms["elements"], scaled_positions=jarvis_atoms["coords"], cell=jarvis_atoms["lattice_mat"],
                 pbc=True)


panels = json.loads((HERE / "figure_2_data.json").read_text())["panels"]
folder = HERE / "example_structures"
folder.mkdir(exist_ok=True)
summary = {}
for modality, panel in panels.items():
    wanted = panel["example"]["id"]
    records = json.loads((DATASETS / f"{modality}.json").read_text())["records"]
    record = next(record for record in records if record["id"] == wanted)
    atoms = to_ase(record["atoms"])
    drawing = crystal_shapes(atoms)
    (folder / f"{modality}.json").write_text(json.dumps(drawing))
    save_svg(drawing, folder / f"{modality}.svg")
    summary[modality] = {"id": wanted, "formula": record["formula"], "n_atoms_in_the_dataset_cell": len(atoms),
                         "elements": drawing["elements"]}
    print(modality, wanted, record["formula"], len(atoms), "atoms")
(HERE / "example_structures.json").write_text(json.dumps(summary, indent=1))
