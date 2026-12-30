"""Draw a crystal structure as a ball-and-stick picture with OVITO.

    /data/ccamp104/envs/crystal-drawings/bin/python draw_crystal.py

The function draw_crystal() is what the figure scripts import. Run as a script, this file
draws the six candidate materials of the figure of the distributional evaluation into
sample_drawings/ and puts them on one sheet, sample_drawings.png, so that the style can be judged.

The style: small matte spheres in softened Jmol colours with radii that follow the covalent
radii, thin bonds in the colours of their atoms, a thin grey outline of the drawn cell, a
transparent background, and atoms that fade towards white with their distance from the viewer.

The environment was made with:
    /usr/bin/python3.12 -m venv /data/ccamp104/envs/crystal-drawings
    /data/ccamp104/envs/crystal-drawings/bin/pip install ovito==3.18.0 pymatgen ase matplotlib
"""
import io
import itertools
import json
from pathlib import Path

import numpy as np
from ase.data import atomic_numbers, covalent_radii
from ase.data.colors import jmol_colors
from ase.io import read
from ovito.io.ase import ase_to_ovito
from ovito.modifiers import CreateBondsModifier
from ovito.pipeline import Pipeline, StaticSource
from ovito.vis import TachyonRenderer, Viewport
from pymatgen.io.ase import AseAtomsAdaptor
from pymatgen.symmetry.analyzer import SpacegroupAnalyzer

HERE = Path(__file__).resolve().parent

RADIUS_SCALE = 0.42        # radius of a sphere = this factor x covalent radius of the element
BOND_FACTOR = 1.2          # two atoms are bonded if their distance is below this factor x the sum of their covalent radii
BOND_WIDTH = 0.16          # angstrom
WHITE_SHARE = 0.25         # how much white is mixed into the Jmol colour of an element
VACUUM_AXIS = 12.0         # a cell axis longer than this (angstrom) is taken as the vacuum direction of a layer
CAMERA_BULK = (-1.0, -2.2, -0.9)     # viewing direction for a bulk crystal
CAMERA_LAYER = (-0.6, -2.2, -1.1)    # viewing direction for a two-dimensional layer
EDGE = 0.02                # an atom this close (in fractions of the drawn block) to a face is repeated on the opposite face


def element_colour(element):
    return tuple((1 - WHITE_SHARE) * jmol_colors[atomic_numbers[element]] + WHITE_SHARE)


def conventional_cell(atoms):
    """The conventional cell of a bulk crystal, for example the cube of rock salt instead of its primitive cell."""
    structure = AseAtomsAdaptor.get_structure(atoms)
    return AseAtomsAdaptor.get_atoms(SpacegroupAnalyzer(structure, symprec=0.05).get_conventional_standard_structure())


def block_to_draw(atoms, repeat, close_faces):
    """Repeat the cell. If close_faces, also repeat every atom that lies on a face of the block on the opposite face."""
    block = atoms.repeat(repeat)
    block.wrap()
    fractional = block.get_scaled_positions()
    extra = []
    for number, position in enumerate(fractional):
        on_face = [axis for axis in range(3) if position[axis] < EDGE] if close_faces else []
        for count in range(1, len(on_face) + 1):
            for axes in itertools.combinations(on_face, count):
                copy = block[number:number + 1].copy()
                copy.translate(sum(block.cell[axis] for axis in axes))
                extra.append(copy)
    for copy in extra:
        block += copy
    block.pbc = False          # the picture is a finite piece of the crystal, so no bond crosses the outline
    return block


def draw_crystal(atoms, png_file, repeat=None, conventional=True, outline=None, camera_dir=None, pixels=1200):
    """Draw an ASE Atoms object to a PNG file with a transparent background.

    A cell with an axis longer than VACUUM_AXIS is treated as a two-dimensional layer: it is
    repeated 3 x 3 times in the plane and drawn without the cell outline. Any other cell is
    replaced by its conventional cell and drawn once, with the outline and with the atoms on
    its faces shown on every face.
    """
    lengths = atoms.cell.lengths()
    is_layer = bool((lengths > VACUUM_AXIS).any())
    if not is_layer and conventional:
        atoms = conventional_cell(atoms)
        lengths = atoms.cell.lengths()
    if repeat is None:
        repeat = [1 if length > VACUUM_AXIS else 3 for length in lengths] if is_layer else [1, 1, 1]
    if outline is None:
        outline = not is_layer
    block = block_to_draw(atoms, repeat, close_faces=not is_layer)

    data = ase_to_ovito(block)
    types = data.particles_.particle_types_
    elements = [particle_type.name for particle_type in types.types]
    for element in elements:
        particle_type = types.type_by_id_(types.type_by_name(element).id)
        particle_type.radius = RADIUS_SCALE * covalent_radii[atomic_numbers[element]]
        particle_type.color = element_colour(element)
    data.cell_.vis.enabled = outline
    data.cell_.vis.line_width = 0.03
    data.cell_.vis.rendering_color = (0.6, 0.6, 0.6)

    # Bonds join atoms of different elements. In a crystal of one element they join equal atoms.
    bonds = CreateBondsModifier(mode=CreateBondsModifier.Mode.Pairwise)
    for first, second in itertools.combinations_with_replacement(elements, 2):
        if first != second or len(elements) == 1:
            reach = covalent_radii[atomic_numbers[first]] + covalent_radii[atomic_numbers[second]]
            bonds.set_pairwise_cutoff(first, second, BOND_FACTOR * reach)
    bonds.vis.width = BOND_WIDTH

    pipeline = Pipeline(source=StaticSource(data=data))
    pipeline.modifiers.append(bonds)
    pipeline.add_to_scene()
    if camera_dir is None:
        camera_dir = CAMERA_LAYER if is_layer else CAMERA_BULK
    view = Viewport(type=Viewport.Type.Ortho, camera_dir=camera_dir)
    view.zoom_all(size=(pixels, pixels))
    view.render_image(filename=str(png_file), size=(pixels, pixels), alpha=True, crop=True,
                      renderer=TachyonRenderer(shadows=False, ambient_occlusion=True, direct_light_intensity=0.9),
                      fog_enabled=True, fog_intensity=0.45, fog_color=(1.0, 1.0, 1.0))
    pipeline.remove_from_scene()
    return elements


def sample_sheet():
    """Draw the six candidate materials and put the drawings on one sheet."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    samples = HERE.parent / "experiment_2_images"
    names = {"MgCl2-85b63b2e4472_1x1x1_001": "MgCl$_2$", "PtS2-b4af6c0363a1_1x1x1_001": "PtS$_2$",
             "MoSSe-de7ac5fc6945_1x1x1_001": "MoSSe", "JVASP-19679": "ZrN", "JVASP-1008": "Sn", "JVASP-34498": "BaF$_2$"}
    folder = HERE / "sample_drawings"
    folder.mkdir(exist_ok=True)
    fig, axes = plt.subplots(2, 3, figsize=(7.5, 5.4))
    panels = iter(axes.ravel())
    for modality in ["stem", "xrd"]:
        for line in (samples / modality / "with_image" / "samples" / "materials.jsonl").open():
            record = json.loads(line)
            atoms = read(io.StringIO(record["target_poscar"]), format="vasp")
            png_file = folder / f"{record['id']}.png"
            elements = draw_crystal(atoms, png_file)
            ax = next(panels)
            ax.imshow(plt.imread(png_file))
            ax.axis("off")
            ax.set_title(names[record["id"]], fontsize=9)
            for number, element in enumerate(elements):
                ax.plot([], [], "o", color=element_colour(element), markeredgecolor="0.4", markeredgewidth=0.4, label=element)
            ax.legend(fontsize=7, frameon=False, loc="lower center", bbox_to_anchor=(0.5, -0.12), ncol=3,
                      handletextpad=0.1, columnspacing=1.0)
    fig.tight_layout()
    fig.savefig(HERE / "sample_drawings.png", dpi=220)
    print("wrote", HERE / "sample_drawings.png")


if __name__ == "__main__":
    sample_sheet()
