"""Figure 1: overview schematic of CharacterizationBench, drawn by code.

Panel A  The procedure shared by all modalities, in five stages, followed for one material (Pa3Hg).
Panel B  The eight modalities on one axis of photon energy. Every box holds a sketch of one example
         experimental input (the examples of Figure 2), and the crystal of that example stands above it.

Reads   ../figure_2_data_overview/figure_2_data.json           one example experimental input per modality
        ../figure_2_data_overview/example_structures/*.json    the crystal drawing of each example
        example_material.json                                  Pa3Hg: cell, atoms, XRD peaks, drawing
                                                               (written by draw_example_material.py)
Writes  figure_1_schematic.pdf and .png                        the figure
        ../../paper/paper/figures/fig_overview_schematic.pdf   the copy for the manuscript, if that folder exists

Everything is placed by hand on a page that is measured in millimetres: x runs from 0 at the left
edge to WIDTH, and y runs from 0 at the bottom edge to HEIGHT. The figure is 16 cm wide, the width at
which the manuscript includes it, so a text of 6 pt in this script is 6 pt in print. Nothing is
random, and the PDF file carries no date, so two runs write the same file.

Run:    conda activate atomgpt && python make_figure_1.py      (needs numpy and matplotlib only)
"""
import json
import shutil
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_rgb
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "crystal_drawings"))
from draw_shapes import draw_element_badge, draw_shapes  # noqa: E402

HERE = Path(__file__).resolve().parent
FIGURE_2 = HERE.parent / "figure_2_data_overview"
PAPER_COPY = HERE.parent.parent / "paper" / "paper" / "figures" / "fig_overview_schematic.pdf"

# ------------------------
# The words of the figure. Change them here.
# ------------------------
SHOW_PANEL_TITLES = False       # Science prefers the titles in the caption (decision of 2026-12-30)
PANEL_TITLES = {
    "A": "One fine-tuning and evaluation procedure for every modality",
    "B": "Eight characterization modalities across the electromagnetic spectrum",
}
AXIS_NOTE = "photon energy (neutron and electron probes at equivalent energy)"
STAGE_TITLES = [
    ["Crystal structures", "with simulated", "experimental inputs"],
    ["Prompt"],
    [],
    ["Generated crystal", "structure"],
    ["Evaluation against the", "target crystal"],
]
OPTIONAL = "[optional]"
INPUT_FIELD = "Experimental input"
# The prompt of the figure prints the XRD peaks of the example material as "two-theta (relative height)".
# It prints the first PRINTED_PEAKS peaks and then "...".
PRINTED_PEAKS = 3
# The XRD peaks of the example material Pa3Hg as its record in the XRD dataset of the benchmark gives them:
# (two-theta in degrees, relative height). These are the numbers of the sample prompt in the supplement.
# The figure draws its XRD pattern from them and prints the first PRINTED_PEAKS of them.
DATASET_XRD_PEAKS = [(33.4, 1.0), (38.8, 0.56), (56.1, 0.37), (66.9, 0.46), (70.3, 0.13), (83.3, 0.07)]
# The words that stand before the peaks in the text of an XRD prompt of the benchmark. The full text is
# "Powder XRD pattern, Cu K-alpha, up to 20 tallest peaks, 2-theta 0-90 degrees (intensity, tallest = 1): ...".
# The figure leaves out the middle part and prints "..." in its place.
XRD_TEXT_LINES = ["Powder XRD pattern,", "..., 2-theta 0-90 degrees", "(intensity, tallest = 1):"]
INTENSITY_LABEL = "intensity"
# The label below every sketch of an experimental input: the unit of its horizontal axis, as in Figure 2.
AXIS_LABELS = {"nqr": "MHz", "ins": "cm$^{-1}$", "raman": "cm$^{-1}$", "ir": "cm$^{-1}$", "uvvis": "eV", "edos": "eV",
               "xrd": "2\u03b8 (\u00b0)"}
LLM_NOTE = "experimental input\nas text"
VLM_NOTE = "experimental input as\ntext or as an image"
# The model families of the benchmark, written as text (Science asks for no logos in figures).
LLM_FAMILIES = "Qwen3, Gemma-3,\nLlama-3.1, Mistral-Nemo"
VLM_FAMILIES = "Qwen3-VL, Pixtral,\nLlama-3.2-Vision"
SAMPLES_PER_STRUCTURE = 100                    # sampled predictions of the distributional evaluation

# ------------------------
# Sizes and colours
# ------------------------
WIDTH, HEIGHT = 160.0, 98.5      # millimetres
LETTER, TEXT, SMALL = 7, 6, 5    # type sizes in points: panel letters, labels, details
SANS, MONO = "DejaVu Sans", "DejaVu Sans Mono"      # both come with matplotlib, so every computer has them

INK = "#1A1A1A"
GREY = "#5F6670"
LIGHT_GREY = "#9AA0A6"
PURPLE = "#5E3C99"
RED = "#B5362B"
TEAL = "#0F6E73"
VIOLET = "#7A3FC4"
XRAY_BLUE = "#1A6A91"
NAVY = "#1B2559"
ORANGE = "#A34E09"
BLUE = "#2463C7"
RADIO = "#3F2378"
MICROWAVE = "#7657B5"
RAINBOW = ["#E0302A", "#F28E1C", "#F2D21C", "#3BA84A", "#1FA6C9", "#2D5BD1", "#7A3FC4"]

XRD_HALF_WIDTH = 0.5             # degrees two-theta; every XRD peak is drawn as a Lorentzian of this half width (as in Figure 2)

# ------------------------
# The modalities panel (panel B, the lower one): where things are
# ------------------------
BAR_LEFT, BAR_RIGHT = 8.0, 152.0             # the spectrum bar, mm
BAR_BOTTOM, BAR_HEIGHT = 7.5, 6.5
LOG_ENERGY_LEFT, LOG_ENERGY_RIGHT = -8.5, 6.8       # log10 of the photon energy in eV at the two ends of the bar

# The bands of the bar: name, upper end in eV, colour. The ends are the usual boundaries by wavelength.
BANDS = [
    ("Radio", 1.24e-6, RADIO),             # up to 300 MHz
    ("Microwave", 1.24e-3, MICROWAVE),     # up to 300 GHz
    ("Infrared", 1.65, RED),               # down to 750 nm
    ("visible", 3.26, None),               # 750 to 380 nm, drawn as a rainbow strip
    ("UV", 124.0, VIOLET),                 # down to 10 nm
    ("X-ray", 1.24e5, XRAY_BLUE),          # down to 0.01 nm
    ("\u03b3", None, NAVY),                # gamma rays, to the end of the bar
]
TICKS = [("\u00b5eV", 1e-6), ("meV", 1e-3), ("1 eV", 1.0), ("keV", 1e3), ("MeV", 1e6)]

BOX_WIDTH, BOX_HEIGHT = 12.5, 13.0
BOX_BOTTOM = 21.5                # y of the bottom of every modality box
CRYSTAL_SIZE = 10.0
# One line per modality, in the order of the energies: key in the data files, name, energy (eV) at which
# its dotted line meets the bar, x of the centre of its box (mm), colour, and the probe that falls on the
# crystal (photon, neutron or electron). The energies are schematic.
MODALITIES = [
    ("nqr", "NQR", 4.1e-7, 27.9, PURPLE, "photon"),          # 100 MHz; the NQR lines of the dataset are most frequent near 86 MHz
    ("ins", "INS", 1.24e-3, 53.2, TEAL, "neutron"),          # neutrons, placed at the boundary of microwave and infrared
    ("raman", "Raman", 1.0e-2, 66.9, RED, "photon"),         # a Raman shift of about 80 cm^-1
    ("ir", "IR", 0.11, 80.6, RED, "photon"),                 # about 890 cm^-1
    ("uvvis", "UV-Vis", 3.3, 94.3, VIOLET, "photon"),        # the boundary of visible and ultraviolet light
    ("edos", "eDOS", 26.0, 108.0, VIOLET, "photon"),
    ("xrd", "XRD", 8.05e3, 124.8, XRAY_BLUE, "photon"),      # copper K-alpha radiation
    ("stem", "STEM", 1.0e6, 144.5, NAVY, "electron"),        # electrons, placed at 1 MeV
]

# ------------------------
# The procedure panel (panel A, the upper one): where things are
# ------------------------
STAGE_LEFT, STAGE_BOTTOM, STAGE_HEIGHT = 1.0, 54.5, 39.0
STAGE_WIDTHS = [24.0, 33.5, 26.5, 26.1, 37.5]
STAGE_GAP = 2.6
STAGE_COLOURS = [GREY, PURPLE, GREY, ORANGE, TEAL]
HISTOGRAM = [2, 5, 9, 7, 4, 2, 1, 1]         # heights of the bars of the small error histogram (a sketch, not data)


# ------------------------
# Small drawing tools
# ------------------------
def lighter(colour, share):
    """The colour mixed with this share of white."""
    rgb = np.array(to_rgb(colour))
    return tuple(rgb + (1 - rgb) * share)


def inset(page, x, y, width, height):
    """A small empty drawing area at this place of the page (mm)."""
    ax = page.figure.add_axes([x / WIDTH, y / HEIGHT, width / WIDTH, height / HEIGHT])
    ax.axis("off")
    return ax


def box(page, x, y, width, height, colour, fill=None, corner=1.2, line=0.6):
    """A rounded box with an edge of this colour. Without fill, the inside is a light tint of the colour."""
    fill = lighter(colour, 0.90) if fill is None else fill
    page.add_patch(FancyBboxPatch((x, y), width, height, boxstyle=f"round,pad=0,rounding_size={corner}",
                                  facecolor=fill, edgecolor=colour, linewidth=line))


def write(page, x, y, text, size=TEXT, colour=INK, ha="left", va="center", **style):
    return page.text(x, y, text, fontsize=size, color=colour, ha=ha, va=va, linespacing=1.2, **style)


def arrow(page, points, colour=GREY, line=0.9, head=1.3):
    """A line through the points with an arrowhead at the last point."""
    points = np.array(points, dtype=float)
    direction = points[-1] - points[-2]
    direction = direction / np.linalg.norm(direction)
    side = np.array([-direction[1], direction[0]])
    base = points[-1] - head * direction
    shaft = np.vstack([points[:-1], base])
    page.plot(shaft[:, 0], shaft[:, 1], color=colour, linewidth=line, solid_capstyle="butt", solid_joinstyle="miter")
    page.add_patch(Polygon([points[-1], base + 0.55 * head * side, base - 0.55 * head * side],
                           closed=True, facecolor=colour, edgecolor="none"))


def wavy_arrow(page, start, end, colour, waves=2.5, height=0.55, head=1.3):
    """A wavy line from start to end with an arrowhead at end: radiation that falls on a crystal."""
    start, end = np.array(start, dtype=float), np.array(end, dtype=float)
    direction = (end - start) / np.linalg.norm(end - start)
    side = np.array([-direction[1], direction[0]])
    base = end - head * direction
    along = np.linspace(0, 1, 80)
    wave = height * np.sin(2 * np.pi * waves * along)
    line = start + np.outer(along, base - start) + np.outer(wave, side)
    page.plot(line[:, 0], line[:, 1], color=colour, linewidth=0.7, solid_capstyle="butt")
    page.add_patch(Polygon([end, base + 0.55 * head * side, base - 0.55 * head * side],
                           closed=True, facecolor=colour, edgecolor="none"))


def draw_probe(page, kind, tip, colour, length=6.8):
    """The probe that falls on a crystal from the upper left at 45 degrees, ending at tip.

    Every probe is a small ball with its symbol and an arrow: gamma for a photon, n for a neutron and
    e- for an electron. The arrow of a photon is wavy, and the arrow of a neutron or an electron is straight.
    """
    direction = np.array([1.0, -1.0]) / np.sqrt(2)
    tip = np.array(tip, dtype=float)
    tail = tip - length * direction
    if kind == "photon":
        wavy_arrow(page, tail + 1.3 * direction, tip, colour)
    else:
        arrow(page, [tail + 1.3 * direction, tip], colour=colour, line=0.7)
    page.add_patch(Circle(tail, 1.3, facecolor=colour, edgecolor="none"))
    symbol = {"photon": "\u03b3", "neutron": "n", "electron": "e\u207b"}[kind]
    write(page, tail[0], tail[1], symbol, size=SMALL, colour="white", ha="center")


def draw_crystal(page, drawing, x_centre, y_centre, size):
    """A ball-and-stick crystal in a square of this size (mm)."""
    ax = inset(page, x_centre - size / 2, y_centre - size / 2, size, size)
    draw_shapes(ax, drawing, outline_width=0.3, margin=0.02)


def faded(drawing, share):
    """A copy of a crystal drawing with every colour mixed with this share of white."""
    shapes = [dict(shape, colour=list(lighter(shape["colour"], share))) for shape in drawing["shapes"]]
    return dict(drawing, shapes=shapes)


def sheared(drawing, shear, stretch):
    """A copy of a crystal drawing that leans sideways and is stretched upwards.

    It stands for a prediction that is close to the target crystal but not equal to it.
    """
    def move(point):
        return [point[0] + shear * point[1], stretch * point[1]]

    shapes = []
    for shape in drawing["shapes"]:
        shape = dict(shape)
        if shape["kind"] == "atom":
            shape["x"], shape["y"] = move([shape["x"], shape["y"]])
        elif shape["kind"] == "bond":
            shape["corners"] = [move(corner) for corner in shape["corners"]]
        else:
            shape["ends"] = [move(end) for end in shape["ends"]]
        shapes.append(shape)
    left, right, bottom, top = drawing["limits"]
    corners = np.array([move([x, y]) for x in (left, right) for y in (bottom, top)])
    limits = [corners[:, 0].min(), corners[:, 0].max(), corners[:, 1].min(), corners[:, 1].max()]
    return dict(drawing, shapes=shapes, limits=limits)


def sum_of_lorentzians(positions, heights, x, half_width):
    """One Lorentzian per peak, added up and divided by the largest value."""
    distance = (x[:, None] - np.asarray(positions)[None, :]) / half_width
    total = (np.asarray(heights)[None, :] / (1 + distance**2)).sum(axis=1)
    return total / total.max()


def draw_curve(ax, x, y, colour, line=0.5):
    """A curve with a light filling below it, without axes."""
    ax.fill_between(x, y, color=lighter(colour, 0.80), linewidth=0)
    ax.plot(x, y, color=colour, linewidth=line)
    ax.set_xlim(x[0], x[-1])
    ax.set_ylim(0, 1.08)


def draw_experimental_input(ax, modality, example, colour):
    """The sketch of one example experimental input, with the same numbers as in Figure 2."""
    if modality == "stem":
        ax.imshow(example["image"], cmap="gray", vmin=0, vmax=255, interpolation="nearest")
        return
    intensity = np.array(example["intensity"])
    if modality == "nqr":      # the stored points are evenly spaced in the logarithm of the frequency
        x = np.arange(len(intensity), dtype=float)
    else:
        x = np.linspace(example["x_range"][0], example["x_range"][1], len(intensity))
    if modality == "xrd":      # a simulated powder pattern is a set of sharp peaks: one Lorentzian per peak
        peaks = intensity > 0
        fine_x = np.linspace(x[0], x[-1], 2000)
        x, intensity = fine_x, sum_of_lorentzians(x[peaks], intensity[peaks], fine_x, XRD_HALF_WIDTH)
    draw_curve(ax, x, intensity, colour)


def draw_axes(page, x, y, width, height, x_label, y_label=None):
    """The two axis lines of a small plot at this place of the page (mm), with a label below the plot
    and, if wanted, a label at the left of the plot."""
    page.plot([x, x, x + width], [y + height, y, y], color=INK, linewidth=0.4, solid_joinstyle="miter")
    write(page, x + width / 2, y - 1.2, x_label, size=SMALL, ha="center")
    if y_label:
        write(page, x - 0.6, y + 0.6, y_label, size=SMALL, ha="right")


def draw_powder_pattern(ax, material, colour):
    """The XRD pattern of the example material of the procedure panel, from 0 to 90 degrees two-theta."""
    x = np.linspace(0, 90, 2000)
    positions = [peak[0] for peak in DATASET_XRD_PEAKS]
    heights = [peak[1] for peak in DATASET_XRD_PEAKS]
    draw_curve(ax, x, sum_of_lorentzians(positions, heights, x, XRD_HALF_WIDTH), colour)


def x_of_energy(energy):
    """Where a photon energy (eV) lies along the spectrum bar (mm)."""
    share = (np.log10(energy) - LOG_ENERGY_LEFT) / (LOG_ENERGY_RIGHT - LOG_ENERGY_LEFT)
    return BAR_LEFT + share * (BAR_RIGHT - BAR_LEFT)


def panel_heading(page, letter, y):
    write(page, 1.0, y, letter, size=LETTER, weight="bold")
    if SHOW_PANEL_TITLES:
        write(page, 5.2, y, PANEL_TITLES[letter])


# ------------------------
# The modalities panel
# ------------------------
def draw_modalities_panel(page, examples, structures):
    panel_heading(page, "B", BOX_BOTTOM + BOX_HEIGHT + CRYSTAL_SIZE + 5.2)
    bar_top = BAR_BOTTOM + BAR_HEIGHT

    # The bar: one rectangle per band, with the name of the band in its lower half.
    left = BAR_LEFT
    for name, upper_end, colour in BANDS:
        right = BAR_RIGHT if upper_end is None else x_of_energy(upper_end)
        if name == "visible":
            step = (right - left) / len(RAINBOW)
            for number, rainbow_colour in enumerate(RAINBOW):
                page.add_patch(Rectangle((left + number * step, BAR_BOTTOM), step, BAR_HEIGHT,
                                         facecolor=rainbow_colour, edgecolor="none"))
        else:
            page.add_patch(Rectangle((left, BAR_BOTTOM), right - left, BAR_HEIGHT, facecolor=colour, edgecolor="none"))
            write(page, (left + right) / 2, BAR_BOTTOM + 1.7, name, colour="white", ha="center")
        left = right

    # A white wave in the upper half of the bar. Its wavelength shrinks from left to right.
    x = np.linspace(BAR_LEFT + 1.0, BAR_RIGHT - 1.0, 4000)
    wavelength = 9.0 * (0.9 / 9.0) ** ((x - x[0]) / (x[-1] - x[0]))      # from 9 mm to 0.9 mm
    phase = np.cumsum(2 * np.pi / wavelength) * (x[1] - x[0])
    page.plot(x, BAR_BOTTOM + 4.7 + 0.95 * np.sin(phase), color="white", linewidth=0.6)

    # The ticks of the energy axis and the note below it.
    for label, energy in TICKS:
        page.plot([x_of_energy(energy)] * 2, [BAR_BOTTOM - 1.0, BAR_BOTTOM], color=INK, linewidth=0.5)
        write(page, x_of_energy(energy), BAR_BOTTOM - 2.6, label, ha="center")
    write(page, BAR_RIGHT, BAR_BOTTOM - 5.7, AXIS_NOTE, size=SMALL, colour=GREY, ha="right", style="italic")

    # One box per modality with a sketch of its example experimental input. A dotted line joins the box to
    # its place on the bar. Above the box stands the crystal of the example, and the probe that falls on it.
    crystal_y = BOX_BOTTOM + BOX_HEIGHT + 0.6 + CRYSTAL_SIZE / 2
    for key, name, energy, x_centre, colour, probe in MODALITIES:
        page.plot([x_of_energy(energy), x_centre], [bar_top, BOX_BOTTOM], color=LIGHT_GREY, linewidth=0.7,
                  linestyle=(0, (1, 1.6)))
        box(page, x_centre - BOX_WIDTH / 2, BOX_BOTTOM, BOX_WIDTH, BOX_HEIGHT, colour)
        write(page, x_centre, BOX_BOTTOM + BOX_HEIGHT - 2.0, name, colour=colour, ha="center", weight="bold")
        if key == "stem":
            sketch = inset(page, x_centre - 4.3, BOX_BOTTOM + 0.8, 8.6, 8.6)
        else:
            sketch = inset(page, x_centre - 5.4, BOX_BOTTOM + 2.7, 10.8, 6.6)
            write(page, x_centre, BOX_BOTTOM + 1.4, AXIS_LABELS[key], size=SMALL, ha="center")
        draw_experimental_input(sketch, key, examples[key]["example"], colour)
        draw_crystal(page, structures[key], x_centre, crystal_y, CRYSTAL_SIZE)
        # The probe ends at the upper left of the drawn crystal, which is smaller than its square in one direction.
        left, right, bottom, top = structures[key]["limits"]
        half_width = CRYSTAL_SIZE / 2 * (right - left) / max(right - left, top - bottom)
        half_height = CRYSTAL_SIZE / 2 * (top - bottom) / max(right - left, top - bottom)
        draw_probe(page, probe, (x_centre - 0.7 * half_width, crystal_y + 0.7 * half_height), colour)


# ------------------------
# The procedure panel
# ------------------------
def stage_heading(page, x, top, number, colour):
    """'Stage N' in bold and the title of the stage below it."""
    write(page, x + 1.3, top - 2.0, f"Stage {number}", colour=colour, weight="bold")
    if STAGE_TITLES[number - 1]:
        write(page, x + 1.3, top - 3.5, "\n".join(STAGE_TITLES[number - 1]), va="top")


def draw_stage_1(page, x, width, top, structures, material):
    """A grid of crystals; one of them is framed, and an arrow leads from it to its XRD pattern."""
    cell_width, cell_height = 7.0, 5.6
    grid_left, grid_top = x + (width - 3 * cell_width) / 2, top - 12.6
    drawings = [structures["nqr"], structures["ir"], structures["raman"],
                structures["ins"], structures["uvvis"], structures["edos"],
                structures["xrd"], material["drawing"], structures["stem"]]
    for number, drawing in enumerate(drawings):
        row, column = divmod(number, 3)
        draw_crystal(page, drawing, grid_left + (column + 0.5) * cell_width, grid_top - (row + 0.5) * cell_height, 5.2)
    # The framed crystal is the example material, in the middle of the bottom row.
    frame_x, frame_y = grid_left + cell_width + 0.3, grid_top - 3 * cell_height + 0.1
    box(page, frame_x, frame_y, cell_width - 0.6, cell_height - 0.2, BLUE, fill="none", corner=0.6, line=0.7)
    middle = grid_left + 1.5 * cell_width
    arrow(page, [(middle, frame_y), (middle, STAGE_BOTTOM + 7.7)], colour=BLUE, line=0.7, head=1.1)
    plot_x, plot_y, plot_width, plot_height = x + 9.6, STAGE_BOTTOM + 3.0, width - 11.2, 4.3
    draw_powder_pattern(inset(page, plot_x, plot_y, plot_width, plot_height), material, BLUE)
    draw_axes(page, plot_x, plot_y, plot_width, plot_height, AXIS_LABELS["xrd"], INTENSITY_LABEL)
    write(page, plot_x + plot_width, plot_y + plot_height - 0.5, "XRD", size=SMALL, colour=BLUE, ha="right", weight="bold")


def draw_stage_2(page, x, width, top, material):
    """The prompt: formula, space group and experimental input. Returns the heights at which the two arrows leave."""
    field_x, field_width = x + 1.2, width - 2.4
    edge = lighter(PURPLE, 0.35)
    # The formula.
    box(page, field_x, top - 10.1, field_width, 3.5, edge, fill="white", corner=0.6, line=0.4)
    write(page, field_x + 1.0, top - 8.35, f"Formula: {material['formula']}", size=SMALL, family=MONO)
    # The space group.
    box(page, field_x, top - 14.3, field_width, 3.5, edge, fill="white", corner=0.6, line=0.4)
    write(page, field_x + 1.0, top - 12.55, f"Space group: {material['space_group']}", size=SMALL, family=MONO)
    write(page, field_x + field_width - 1.0, top - 12.55, OPTIONAL, size=SMALL, colour=GREY, ha="right")
    # The experimental input, as text or as an image.
    box(page, field_x, STAGE_BOTTOM + 1.2, field_width, top - 15.0 - (STAGE_BOTTOM + 1.2), edge, fill="white", corner=0.6, line=0.4)
    write(page, field_x + 1.0, top - 16.8, INPUT_FIELD, size=SMALL, family=MONO)
    write(page, field_x + field_width - 1.0, top - 16.8, OPTIONAL, size=SMALL, colour=GREY, ha="right")
    inner_x, inner_width = field_x + 1.0, field_width - 2.0
    # As text: the words that say which measurement this is and what the numbers mean, and then the peaks.
    text_bottom, text_height = STAGE_BOTTOM + 9.7, 11.2
    box(page, inner_x, text_bottom, inner_width, text_height, edge, corner=0.6, line=0.4)
    first_line = text_bottom + text_height - 1.5
    write(page, inner_x + 0.9, first_line, "as text", size=SMALL, colour=PURPLE)
    peaks = [f"{angle} ({height})" for angle, height in DATASET_XRD_PEAKS]
    lines = XRD_TEXT_LINES + [", ".join(peaks[:2]) + ",", ", ".join(peaks[2:PRINTED_PEAKS]) + ", ..."]
    write(page, inner_x + 8.0, first_line, lines[0], size=SMALL, family=MONO)
    for number, line in enumerate(lines[1:], start=1):
        write(page, inner_x + 0.9, first_line - 2.0 * number, line, size=SMALL, family=MONO)
    write(page, inner_x + inner_width / 2, STAGE_BOTTOM + 8.9, "or", size=SMALL, colour=GREY, ha="center", style="italic")
    # As image: a plot of the pattern with labelled axes.
    image_bottom, image_height = STAGE_BOTTOM + 1.9, 6.2
    box(page, inner_x, image_bottom, inner_width, image_height, edge, corner=0.6, line=0.4)
    write(page, inner_x + 0.9, image_bottom + image_height - 1.1, "as image", size=SMALL, colour=PURPLE)
    plot_x, plot_y, plot_width, plot_height = inner_x + 11.6, image_bottom + 2.4, inner_width - 13.0, image_height - 3.0
    draw_powder_pattern(inset(page, plot_x, plot_y, plot_width, plot_height), material, BLUE)
    draw_axes(page, plot_x, plot_y, plot_width, plot_height, AXIS_LABELS["xrd"], INTENSITY_LABEL)
    return text_bottom + text_height / 2, image_bottom + image_height / 2


def draw_stage_3(page, x, width, top):
    """The two kinds of fine-tuned model. Returns the heights of the middles of the LLM box and of the VLM box."""
    inner_x, inner_width, height = x + 1.2, width - 2.4, 16.7
    models = [("Fine-tuned LLM", LLM_NOTE, LLM_FAMILIES, PURPLE, top - 3.7 - height),
              ("Fine-tuned VLM", VLM_NOTE, VLM_FAMILIES, ORANGE, STAGE_BOTTOM + 1.2)]
    for name, note, families, colour, bottom in models:
        box(page, inner_x, bottom, inner_width, height, colour, corner=0.9)
        write(page, inner_x + 1.1, bottom + height - 2.1, name, colour=colour, weight="bold")
        write(page, inner_x + 1.1, bottom + height - 3.7, note, size=SMALL, va="top")
        write(page, inner_x + 1.1, bottom + height - 8.5, families, size=SMALL, colour=GREY, va="top")
        # The tag in the lower right corner: the model is fine-tuned with low-rank adaptation.
        box(page, inner_x + inner_width - 7.2, bottom + 0.7, 6.5, 2.8, colour, fill="white", corner=0.6, line=0.4)
        write(page, inner_x + inner_width - 3.95, bottom + 2.05, "LoRA", size=SMALL, colour=colour, ha="center")
    return top - 3.7 - height / 2, STAGE_BOTTOM + 1.2 + height / 2


def draw_stage_4(page, x, width, top, material):
    """The generated crystal as the model writes it, and its drawing."""
    lines = [" ".join(f"{length:.2f}" for length in material["lattice_lengths"]),
             " ".join(f"{angle:g}" for angle in material["lattice_angles"])]
    lines += [f"{element} {a:.3f} {b:.3f} {c:.3f}" for element, a, b, c in material["atoms"]]
    box(page, x + 1.2, top - 23.8, width - 2.4, 14.4, lighter(ORANGE, 0.35), fill="white", corner=0.6, line=0.4)
    for number, line in enumerate(lines):
        write(page, x + 2.2, top - 11.0 - 2.2 * number, line, size=SMALL, family=MONO)
    draw_crystal(page, material["drawing"], x + 8.4, STAGE_BOTTOM + 7.7, 12.6)
    for number, (element, colour) in enumerate(material["drawing"]["elements"].items()):
        draw_element_badge(page, x + 19.6, STAGE_BOTTOM + 10.2 - 4.4 * number, element, colour, SMALL, page.transData)


def draw_stage_5(page, x, width, top, structures, material):
    """The two evaluations, one box above the other: text at the left, a small drawing at the right.

    The note of the population evaluation means decoding that takes the most probable token at every step.
    """
    inner_x, inner_width = x + 1.2, width - 2.4
    height = (top - 9.4 - (STAGE_BOTTOM + 1.2) - 1.0) / 2
    lower, upper = STAGE_BOTTOM + 1.2, STAGE_BOTTOM + 1.2 + height + 1.0
    texts = [(upper, "Population evaluation", "one prediction per\ntest structure using\nargmax token sampling", "ccRMSD"),
             (lower, "Distributional evaluation", f"{SAMPLES_PER_STRUCTURE} predictions per\nstructure using\nancestral token sampling", "error histogram")]
    for bottom, title, note, measure in texts:
        box(page, inner_x, bottom, inner_width, height, TEAL, fill="white", corner=0.9, line=0.4)
        write(page, inner_x + 1.0, bottom + height - 0.9, title, size=SMALL, va="top", weight="bold")
        write(page, inner_x + 1.0, bottom + height - 3.4, note, size=SMALL, va="top")
        write(page, inner_x + 1.0, bottom + height - 10.3, measure, colour=TEAL, va="top", weight="bold")

    # Population evaluation: three target crystals (top), each joined to its prediction (bottom).
    targets = [structures["uvvis"], material["drawing"], structures["ins"]]
    leans = [(0.18, 1.0), (-0.12, 1.12), (0.10, 0.9)]
    for number, (target, (shear, stretch)) in enumerate(zip(targets, leans)):
        x_centre = inner_x + inner_width - 9.9 + 3.7 * number
        draw_crystal(page, target, x_centre, upper + 7.6, 3.6)
        draw_crystal(page, sheared(target, shear, stretch), x_centre, upper + 2.7, 3.6)
        page.plot([x_centre, x_centre], [upper + 4.7, upper + 5.6], color=GREY, linewidth=0.7)

    # Distributional evaluation: one crystal with faded copies around it, and a histogram of errors.
    x_centre, y_centre = inner_x + inner_width - 8.1, lower + 5.2
    for dx, dy in [(-0.8, 0.8), (0.8, 0.8), (-0.8, -0.8), (0.8, -0.8)]:
        draw_crystal(page, faded(material["drawing"], 0.65), x_centre + dx, y_centre + dy, 4.4)
    draw_crystal(page, material["drawing"], x_centre, y_centre, 4.4)
    bar_width, bars_left, bars_bottom = 0.6, inner_x + inner_width - 5.3, lower + 1.4
    for number, count in enumerate(HISTOGRAM):
        page.add_patch(Rectangle((bars_left + number * bar_width, bars_bottom), bar_width - 0.1, count * 0.85,
                                 facecolor=TEAL, edgecolor="none"))
    page.plot([bars_left - 0.3, bars_left + len(HISTOGRAM) * bar_width + 0.2], [bars_bottom] * 2, color=INK, linewidth=0.5)


def draw_procedure_panel(page, structures, material):
    panel_heading(page, "A", STAGE_BOTTOM + STAGE_HEIGHT + 2.6)
    top = STAGE_BOTTOM + STAGE_HEIGHT
    lefts = [STAGE_LEFT + sum(STAGE_WIDTHS[:number]) + number * STAGE_GAP for number in range(5)]
    for number, (x, width, colour) in enumerate(zip(lefts, STAGE_WIDTHS, STAGE_COLOURS), start=1):
        box(page, x, STAGE_BOTTOM, width, STAGE_HEIGHT, colour, fill=lighter(colour, 0.93))
        stage_heading(page, x, top, number, colour)
    draw_stage_1(page, lefts[0], STAGE_WIDTHS[0], top, structures, material)
    text_y, image_y = draw_stage_2(page, lefts[1], STAGE_WIDTHS[1], top, material)
    llm_y, vlm_y = draw_stage_3(page, lefts[2], STAGE_WIDTHS[2], top)
    draw_stage_4(page, lefts[3], STAGE_WIDTHS[3], top, material)
    draw_stage_5(page, lefts[4], STAGE_WIDTHS[4], top, structures, material)

    # The arrows between the stages.
    middle = STAGE_BOTTOM + STAGE_HEIGHT / 2
    rights = [x + width for x, width in zip(lefts, STAGE_WIDTHS)]
    arrow(page, [(rights[0], middle), (lefts[1], middle)])
    # The prompt goes to both models when the experimental input is text, and to the VLM when it is an image.
    fork = rights[1] + 1.0
    page.plot([rights[1], fork], [text_y, text_y], color=GREY, linewidth=0.9, solid_capstyle="butt")
    arrow(page, [(fork, text_y), (fork, llm_y), (lefts[2], llm_y)])
    arrow(page, [(fork, text_y), (fork, vlm_y + 3.5), (lefts[2], vlm_y + 3.5)])
    arrow(page, [(rights[1], image_y), (lefts[2], image_y)])
    arrow(page, [(rights[2], middle), (lefts[3], middle)])
    arrow(page, [(rights[3], middle), (lefts[4], middle)])


# ------------------------
def draw_figure():
    plt.rcParams.update({"font.family": SANS, "pdf.fonttype": 42, "ps.fonttype": 42})
    examples = json.loads((FIGURE_2 / "figure_2_data.json").read_text())["panels"]
    structures = {key: json.loads((FIGURE_2 / "example_structures" / f"{key}.json").read_text())
                  for key, *_ in MODALITIES}
    material = json.loads((HERE / "example_material.json").read_text())

    fig = plt.figure(figsize=(WIDTH / 25.4, HEIGHT / 25.4))
    page = fig.add_axes([0, 0, 1, 1])
    page.set_xlim(0, WIDTH)
    page.set_ylim(0, HEIGHT)
    page.axis("off")
    draw_procedure_panel(page, structures, material)
    draw_modalities_panel(page, examples, structures)
    return fig


if __name__ == "__main__":
    fig = draw_figure()
    fig.savefig(HERE / "figure_1_schematic.pdf", metadata={"CreationDate": None})      # no date in the file
    fig.savefig(HERE / "figure_1_schematic.png", dpi=300)
    if PAPER_COPY.parent.exists():
        shutil.copyfile(HERE / "figure_1_schematic.pdf", PAPER_COPY)
        print("copied to", PAPER_COPY)
    print("written to", HERE)
