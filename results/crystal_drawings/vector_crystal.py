"""Work out the vector shapes (spheres, bonds, cell outline) of a ball-and-stick drawing of a crystal.

    /data/ccamp104/envs/crystal-drawings/bin/python vector_crystal.py

The figures of the manuscript use this file. The drawing is made of vector shapes and not of
pixels, so that it stays sharp at any size. crystal_shapes() returns the shapes as a plain
dictionary that can be saved as JSON, draw_shapes.draw_shapes() draws that dictionary into a
matplotlib axes, and save_svg() writes one crystal as an SVG file. Run as a script, this file
draws the six candidate materials of the figure of the distributional evaluation on one sheet,
sample_drawings_vector.pdf and .png.

The style: spheres in softened Jmol colours with radii that follow the covalent radii, thin bonds
in the colours of their atoms, a thin grey outline of the drawn cell, and shapes that fade
towards white with their distance from the viewer. draw_crystal.py draws the same picture as a
pixel image with OVITO; it is the older version and is no longer used by the figures.

This file needs ase, pymatgen, numpy and matplotlib.
"""
import io
import itertools
import json
from pathlib import Path

import numpy as np
from ase.data import atomic_numbers, covalent_radii
from ase.data.colors import jmol_colors
from pymatgen.io.ase import AseAtomsAdaptor
from pymatgen.symmetry.analyzer import SpacegroupAnalyzer

from draw_shapes import draw_shapes

HERE = Path(__file__).resolve().parent
RADIUS_SCALE = 0.42        # radius of a sphere = this factor x covalent radius of the element
BOND_FACTOR = 1.2          # two atoms are bonded if their distance is below this factor x the sum of their covalent radii
BOND_WIDTH = 0.16          # angstrom
WHITE_SHARE = 0.25         # how much white is mixed into the Jmol colour of an element
VACUUM_AXIS = 12.0         # a cell axis longer than this (angstrom) is taken as the vacuum direction of a layer
CAMERA_BULK = (-1.0, -2.2, -0.9)     # viewing direction for a bulk crystal
CAMERA_LAYER = (-0.6, -2.2, -1.1)    # viewing direction for a two-dimensional layer
EDGE = 0.02                # an atom this close (in fractions of the drawn block) to a face is repeated on the opposite face
FOG = 0.45                 # the farthest shape is mixed with this share of white
OUTLINE_COLOUR = (0.6, 0.6, 0.6)
OUTLINE_PIECES = 24        # every edge of a unit cell is cut into this many pieces, so that atoms can hide parts of it
LAYER_MARGIN = 0.9         # the box of a layer reaches this far (angstrom) above and below its outermost atoms
BOND_DARKER = 0.12         # a bond is this much darker than its atom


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


def crystal_shapes(atoms, repeat=None, conventional=True, outline=None, camera_dir=None, layer=None):
    """Return the shapes of the drawing of an ASE Atoms object, ordered from far to near, as a dictionary.

    repeat says how many unit cells are drawn along each axis. With outline, thin lines mark the edges of
    every unit cell. By default a bulk crystal is one conventional cell with lines, and a layer is three by
    three cells without lines. A crystal counts as a layer if one of its cell axes is longer than VACUUM_AXIS,
    unless layer says True or False (a bulk crystal can also have a long axis).
    """
    lengths = atoms.cell.lengths()
    is_layer = bool((lengths > VACUUM_AXIS).any()) if layer is None else layer
    if not is_layer and conventional:
        atoms = conventional_cell(atoms)
        lengths = atoms.cell.lengths()
    if repeat is None:
        repeat = [1 if length > VACUUM_AXIS else 3 for length in lengths] if is_layer else [1, 1, 1]
    if outline is None:
        outline = not is_layer
    if camera_dir is None:
        camera_dir = CAMERA_LAYER if is_layer else CAMERA_BULK
    block = block_to_draw(atoms, repeat, close_faces=outline)      # with cell lines, the atoms on the faces are shown on every face
    symbols = block.get_chemical_symbols()
    elements = list(dict.fromkeys(symbols))
    positions = block.positions
    radii = np.array([RADIUS_SCALE * covalent_radii[atomic_numbers[symbol]] for symbol in symbols])
    colours = np.array([element_colour(symbol) for symbol in symbols])

    # The picture plane: the viewer looks along `away`, and the z-axis of the crystal points up in the picture.
    away = np.array(camera_dir, dtype=float)
    away /= np.linalg.norm(away)
    right = np.cross(away, [0.0, 0.0, 1.0])
    right /= np.linalg.norm(right)
    up = np.cross(right, away)

    def flat(point):
        return [float(point @ right), float(point @ up)]

    shapes = []      # pairs of (distance from the viewer, shape)
    for position, radius, colour in zip(positions, radii, colours):
        x, y = flat(position)
        shapes.append((position @ away, {"kind": "atom", "x": x, "y": y, "radius": float(radius), "colour": colour}))

    # Bonds join atoms of different elements. In a crystal of one element they join equal atoms.
    for first, second in itertools.combinations(range(len(block)), 2):
        if symbols[first] == symbols[second] and len(elements) > 1:
            continue
        distance = np.linalg.norm(positions[second] - positions[first])
        if distance > BOND_FACTOR * (radii[first] + radii[second]) / RADIUS_SCALE:
            continue
        if distance <= radii[first] + radii[second]:
            continue      # the two spheres touch or overlap (a badly predicted structure), so no bond is visible
        direction = (positions[second] - positions[first]) / distance
        start_first = positions[first] + radii[first] * direction        # where the bond leaves the first sphere
        start_second = positions[second] - radii[second] * direction
        middle = (start_first + start_second) / 2
        # Each half of the bond has the colour of its atom and is a thin four-cornered shape in the picture.
        for start, colour in [(start_first, colours[first]), (start_second, colours[second])]:
            (x0, y0), (x1, y1) = flat(start), flat(middle)
            length = np.hypot(x1 - x0, y1 - y0)
            if length < 1e-6:      # the bond points straight at the viewer
                continue
            side_x, side_y = -(y1 - y0) / length * BOND_WIDTH / 2, (x1 - x0) / length * BOND_WIDTH / 2
            corners = [[x0 + side_x, y0 + side_y], [x1 + side_x, y1 + side_y], [x1 - side_x, y1 - side_y], [x0 - side_x, y0 - side_y]]
            shapes.append((((start + middle) / 2) @ away, {"kind": "bond", "corners": corners, "colour": colour * (1 - BOND_DARKER)}))

    if outline:
        # The lines run along the edges of every unit cell of the drawn block. Along each axis they stand at
        # these positions, counted in unit cells. A layer gets a flat box around its atoms and not its tall vacuum.
        unit_cell = np.array(block.cell) / np.array(repeat)[:, None]
        heights = positions @ np.linalg.inv(unit_cell)          # the position of every atom, counted in unit cells
        levels = []
        for axis in range(3):
            if is_layer and lengths[axis] > VACUUM_AXIS:
                margin = LAYER_MARGIN / lengths[axis]
                levels.append([heights[:, axis].min() - margin, heights[:, axis].max() + margin])
            else:
                levels.append(list(range(repeat[axis] + 1)))
        for axis in range(3):
            first_other, second_other = [other for other in range(3) if other != axis]
            pieces = OUTLINE_PIECES * max(1, repeat[axis])
            for i in levels[first_other]:
                for j in levels[second_other]:
                    line_start = i * unit_cell[first_other] + j * unit_cell[second_other] + levels[axis][0] * unit_cell[axis]
                    line_end = i * unit_cell[first_other] + j * unit_cell[second_other] + levels[axis][-1] * unit_cell[axis]
                    for piece in range(pieces):
                        start = line_start + (line_end - line_start) * piece / pieces
                        end = line_start + (line_end - line_start) * (piece + 1) / pieces
                        if (np.linalg.norm(positions - (start + end) / 2, axis=1) < radii).any():      # this piece is inside a sphere
                            continue
                        shapes.append((((start + end) / 2) @ away, {"kind": "outline", "ends": [flat(start), flat(end)],
                                                                    "colour": np.array(OUTLINE_COLOUR)}))

    # Shapes far from the viewer fade towards white, and far shapes are drawn first.
    depths = np.array([depth for depth, _ in shapes])
    nearest, farthest = depths.min(), depths.max()
    ordered = []
    for depth, shape in sorted(shapes, key=lambda pair: -pair[0]):
        white = FOG * (depth - nearest) / max(farthest - nearest, 1e-9)
        shape["colour"] = [round(float(value + (1 - value) * white), 4) for value in shape["colour"]]
        ordered.append(shape)

    flat_positions = np.array([flat(position) for position in positions])
    limits = [float((flat_positions[:, 0] - radii).min()), float((flat_positions[:, 0] + radii).max()),
              float((flat_positions[:, 1] - radii).min()), float((flat_positions[:, 1] + radii).max())]
    if outline:
        ends = np.array([end for shape in ordered if shape["kind"] == "outline" for end in shape["ends"]])
        limits = [min(limits[0], ends[:, 0].min()), max(limits[1], ends[:, 0].max()),
                  min(limits[2], ends[:, 1].min()), max(limits[3], ends[:, 1].max())]
    return {"shapes": ordered, "limits": [round(float(value), 4) for value in limits],
            "elements": {element: [round(float(value), 4) for value in element_colour(element)] for element in elements}}


def save_svg(drawing, svg_file, inches=2.0):
    """Write one crystal drawing as an SVG file with a transparent background."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig = plt.figure(figsize=(inches, inches))
    draw_shapes(fig.add_axes([0, 0, 1, 1]), drawing)
    fig.savefig(svg_file, transparent=True)
    plt.close(fig)


def sample_sheet():
    """Draw the six candidate materials as vector graphics on one sheet."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from ase.io import read

    samples = HERE.parent / "experiment_2_images"
    names = {"MgCl2-85b63b2e4472_1x1x1_001": "MgCl$_2$", "PtS2-b4af6c0363a1_1x1x1_001": "PtS$_2$",
             "MoSSe-de7ac5fc6945_1x1x1_001": "MoSSe", "JVASP-19679": "ZrN", "JVASP-1008": "Sn", "JVASP-34498": "BaF$_2$"}
    fig, axes = plt.subplots(2, 3, figsize=(7.5, 5.4))
    panels = iter(axes.ravel())
    for modality in ["stem", "xrd"]:
        for line in (samples / modality / "with_image" / "samples" / "materials.jsonl").open():
            record = json.loads(line)
            drawing = crystal_shapes(read(io.StringIO(record["target_poscar"]), format="vasp"))
            ax = next(panels)
            draw_shapes(ax, drawing)
            ax.set_title(names[record["id"]], fontsize=9)
            for element, colour in drawing["elements"].items():
                ax.plot([], [], "o", color=colour, markeredgecolor="0.4", markeredgewidth=0.4, label=element)
            ax.legend(fontsize=7, frameon=False, loc="lower center", bbox_to_anchor=(0.5, -0.12), ncol=3,
                      handletextpad=0.1, columnspacing=1.0)
    fig.tight_layout()
    fig.savefig(HERE / "sample_drawings_vector.pdf")
    fig.savefig(HERE / "sample_drawings_vector.png", dpi=220)
    print("wrote", HERE / "sample_drawings_vector.pdf")


if __name__ == "__main__":
    sample_sheet()
