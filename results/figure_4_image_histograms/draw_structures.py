"""Step 1 of Figure 4: work out the vector drawing of the true structure of the four materials.

    /data/ccamp104/envs/crystal-drawings/bin/python draw_structures.py

Reads the true structures from ../experiment_2_images/<modality>/with_image/samples/materials.jsonl
and writes structures.json, a list with one entry per material that holds its modality, its id, its
name, its structure and the vector shapes of its drawing (spheres, bonds, cell outline). It also
writes each drawing as structure_<name>.svg. The materials are set in MATERIALS; make_figure_4.py
reads the same choice from structures.json.
"""
import io
import json
import sys
from pathlib import Path

from ase.data import atomic_numbers
from ase.io import read

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "crystal_drawings"))
from vector_crystal import crystal_shapes, save_svg  # noqa: E402

# The four materials of the figure, in the order of its columns: (modality, id, name in the figure, name of the file).
# Rhys chose PtS2 and Sn on 2026-12-23 (decision 93) and added MgCl2 and ZrN later that day (decision 134).
MATERIALS = [("stem", "MgCl2-85b63b2e4472_1x1x1_001", "MgCl$_2$", "MgCl2"),
             ("stem", "PtS2-b4af6c0363a1_1x1x1_001", "PtS$_2$", "PtS2"),
             ("xrd", "JVASP-1008", "Sn", "Sn"),
             ("xrd", "JVASP-19679", "ZrN", "ZrN")]
# How many unit cells are drawn along each axis. The third axis of the layer is its vacuum direction.
REPEATS = {"stem": [3, 3, 1], "xrd": [2, 2, 2]}

structures = []
for modality, material, name, file_name in MATERIALS:
    samples = HERE.parent / "experiment_2_images" / modality / "with_image" / "samples" / "materials.jsonl"
    record = next(json.loads(line) for line in samples.open() if json.loads(line)["id"] == material)
    atoms = read(io.StringIO(record["target_poscar"]), format="vasp")
    drawing = crystal_shapes(atoms, repeat=REPEATS[modality], outline=True)      # several unit cells, each with thin lines
    save_svg(drawing, HERE / f"structure_{file_name}.svg")
    structures.append({"modality": modality, "id": material, "name": name, "target_poscar": record["target_poscar"],
                       "elements": drawing["elements"], "drawing": drawing,
                       "atomic_numbers": {element: int(atomic_numbers[element]) for element in drawing["elements"]}})
(HERE / "structures.json").write_text(json.dumps(structures))
print("wrote the four structure drawings and structures.json")
