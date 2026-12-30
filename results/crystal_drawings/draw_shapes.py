"""Draw the shapes of a crystal drawing into a matplotlib axes as vector graphics.

The shapes are made by vector_crystal.py, which needs ase and pymatgen. This file needs only
numpy and matplotlib, so that every figure script can import it. Because every atom, bond and
cell edge is a vector shape, the drawing stays sharp at any size in a PDF or SVG file.

draw_element_badges() writes the names of the elements below a drawing, each in a small badge of the
colour of its atoms.

A sphere is drawn as a stack of circles that become smaller and lighter towards the upper
left, which gives the impression of a lit ball without any pixel image.
"""
import numpy as np
from matplotlib.patches import Circle, Polygon
from matplotlib.transforms import ScaledTranslation

SHADES = 12            # number of circles that make one sphere
RIM_DARKER = 0.20      # the rim of a sphere is this much darker than the colour of the element
HIGHLIGHT_WHITE = 0.60  # the lightest circle has this share of white
HIGHLIGHT_SHIFT = 0.30  # the lightest circle is shifted by this fraction of the radius, up and to the left
HIGHLIGHT_SIZE = 0.22   # radius of the lightest circle as a fraction of the radius of the sphere


def draw_sphere(ax, x, y, radius, colour, zorder):
    colour = np.array(colour)
    rim = colour * (1 - RIM_DARKER)
    light = colour + (1 - colour) * HIGHLIGHT_WHITE
    ax.add_patch(Circle((x, y), radius, facecolor=rim, edgecolor=colour * 0.55, linewidth=0.25, zorder=zorder))
    for step in range(1, SHADES):
        share = step / (SHADES - 1)
        shift = HIGHLIGHT_SHIFT * radius * share
        ax.add_patch(Circle((x - shift, y + shift), radius * (1 - (1 - HIGHLIGHT_SIZE) * share),
                            facecolor=rim + (light - rim) * share**1.5, edgecolor="none", zorder=zorder))


def draw_shapes(ax, drawing, outline_width=0.4, margin=0.04):
    """Draw a crystal (the dictionary returned by vector_crystal.crystal_shapes) into ax, centred in a square."""
    for zorder, shape in enumerate(drawing["shapes"], start=10):      # the shapes are ordered from far to near
        if shape["kind"] == "atom":
            draw_sphere(ax, shape["x"], shape["y"], shape["radius"], shape["colour"], zorder)
        elif shape["kind"] == "bond":
            ax.add_patch(Polygon(shape["corners"], closed=True, facecolor=shape["colour"], edgecolor="none", zorder=zorder))
        else:      # a piece of the outline of the cell
            (x0, y0), (x1, y1) = shape["ends"]
            ax.plot([x0, x1], [y0, y1], color=shape["colour"], linewidth=outline_width, solid_capstyle="round", zorder=zorder)
    left, right, bottom, top = drawing["limits"]
    side = (1 + 2 * margin) * max(right - left, top - bottom)
    ax.set_xlim((left + right - side) / 2, (left + right + side) / 2)
    ax.set_ylim((bottom + top - side) / 2, (bottom + top + side) / 2)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.patch.set_alpha(0)


def text_colour_on(colour):
    """Black or white, whichever is easier to read on a background of this colour."""
    red, green, blue = colour[:3]
    brightness = 0.299 * red + 0.587 * green + 0.114 * blue
    return "black" if brightness > 0.5 else "white"


def draw_element_badge(target, x, y, element, colour, fontsize, transform):
    """Write the name of an element inside a small rounded badge that has the colour of its atoms.

    target is an axes or a figure, and (x, y) is the centre of the badge in the coordinates of transform.
    """
    badge = target.text(x, y, element, color=text_colour_on(colour), fontsize=fontsize, ha="center", va="center",
                        transform=transform, bbox={"boxstyle": "round,pad=0.25", "facecolor": colour,
                                                   "edgecolor": "0.4", "linewidth": 0.25})
    badge.set_in_layout(False)      # a badge must not change the layout of the panels
    return badge


def draw_element_badges(ax, elements, y=-0.08, fontsize=6.5, step=0.3, per_line=3, line_height=0.16):
    """Draw one badge per element in centred lines below a structure panel.

    elements maps the name of each element to its colour. y is the height of the first line in fractions of
    the panel, and step and line_height are the distances between badges and between lines in inches.
    """
    names = list(elements)
    for line, start in enumerate(range(0, len(names), per_line)):
        row = names[start:start + per_line]
        for number, name in enumerate(row):
            sideways = (number - (len(row) - 1) / 2) * step
            place = ax.transAxes + ScaledTranslation(sideways, -line * line_height, ax.figure.dpi_scale_trans)
            draw_element_badge(ax, 0.5, y, name, elements[name], fontsize, place)
