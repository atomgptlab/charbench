"""Plotting code shared by the two results figures of the paper.

    results/figure_3_model_hypotheses/make_figure_3.py
    results/figure_4_prompt_hypotheses/make_figure_4.py

Every hypothesis is drawn as two panels side by side: the percentage of test structures
matched by StructureMatcher on the left and ccRMSD on the right.
"""
import json
import shutil
from datetime import date

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from hypothesis_pairs import MODALITY_NAMES

GREY = "#9aa0a6"
INK = "#222222"

# How each modality is drawn in both figures: (colour, marker). A modality has its own
# colour and its own marker shape, so it can be told apart without colour as well.
MODALITY_STYLE = {
    "nqr": ("#257de0", "o"),
    "ir": ("#f47230", "s"),
    "raman": ("#00b894", "^"),
    "ins": ("#f2a600", "D"),
    "uvvis": ("#ee7fac", "v"),
    "edos": ("#008a17", "P"),
    "xrd": ("#6a4ce2", "X"),
    "stem": ("#ec4647", "*"),
}

METRIC_LABEL = {"match": "structures matched (%)", "ccrmsd": "ccRMSD (Å)"}

# The ccRMSD axis with a break: linear from 0 to the break, then a break, then 30 Angstrom.
# Above the break the axis is squeezed into one sixth of its length, so that the few runs
# between the break and 30 still fit.
AXIS_END = 30


def broken_ccrmsd_axis(ax, which, break_at):
    """Make the x or the y axis of ax run from 0 to break_at linearly, then a break, then 30."""
    factor = (break_at / 5) / (AXIS_END - break_at)       # space of one Angstrom above the break, relative to below

    def squeeze(values):
        values = np.asarray(values, dtype=float)
        return np.where(values <= break_at, values, break_at + (values - break_at) * factor)

    def unsqueeze(values):
        values = np.asarray(values, dtype=float)
        return np.where(values <= break_at, values, break_at + (values - break_at) / factor)

    step = 1 if break_at <= 5 else 2
    ticks = list(range(0, break_at + 1, step)) + [AXIS_END]
    # The break mark: a gap in the axis line in the middle of the squeezed part, closed by two slashes.
    mark = [break_at + 0.4 * (AXIS_END - break_at), break_at + 0.6 * (AXIS_END - break_at)]
    slashes = dict(color=INK, markersize=5, markeredgewidth=0.6, linestyle="", clip_on=False, zorder=6)
    gap = dict(color="white", linewidth=2, clip_on=False, zorder=5, solid_capstyle="butt")
    if which == "y":
        ax.set_yscale("function", functions=(squeeze, unsqueeze))
        ax.set_yticks(ticks, [str(tick) for tick in ticks])
        ax.set_ylim(0, AXIS_END)
        ax.plot([0, 0], mark, transform=ax.get_yaxis_transform(), **gap)
        ax.plot([0, 0], mark, transform=ax.get_yaxis_transform(), marker=[(-1, -0.5), (1, 0.5)], **slashes)
    else:
        ax.set_xscale("function", functions=(squeeze, unsqueeze))
        ax.set_xticks(ticks, [str(tick) for tick in ticks])
        ax.set_xlim(0, AXIS_END)
        ax.plot(mark, [0, 0], transform=ax.get_xaxis_transform(), **gap)
        ax.plot(mark, [0, 0], transform=ax.get_xaxis_transform(), marker=[(-0.5, -1), (0.5, 1)], **slashes)


def style():
    """Type sizes for a figure that is as wide as the page of the paper."""
    plt.rcParams.update({
        "font.size": 7, "axes.labelsize": 7, "axes.titlesize": 7, "legend.fontsize": 6.5,
        "xtick.labelsize": 6.5, "ytick.labelsize": 6.5,
        "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6,
        "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.minor.width": 0.4, "ytick.minor.width": 0.4,
        "legend.frameon": False, "savefig.dpi": 300, "pdf.fonttype": 42,
    })


def pair_scatter(ax, pairs, metric, old_label, new_label, ccrmsd_limit=None, marker_size=20):
    """One dot per pair of runs: the old run on the horizontal axis, the new run on the vertical axis.

    A dot on the grey diagonal has the same value in both runs. The ccRMSD axes run
    linearly from 0 to ccrmsd_limit. Without a limit they have a break: linear from 0 to
    10 Angstrom, then 30. marker_size is the area of a dot (smaller for a small panel).
    """
    if len(pairs) == 0:
        ax.text(0.5, 0.5, "No data", transform=ax.transAxes, ha="center", va="center", color=GREY)
    for modality, (colour, marker) in MODALITY_STYLE.items():
        part = pairs[pairs["modality"] == modality]
        ax.scatter(part[metric + "_old"], part[metric + "_new"], s=1.7 * marker_size if marker == "*" else marker_size, marker=marker,
                   color=colour, alpha=0.8, edgecolor="white", linewidth=0.4, zorder=3, clip_on=False)
    values = list(pairs[metric + "_old"]) + list(pairs[metric + "_new"])
    if metric == "match":
        low, high = 0, 10 * (max(values + [10]) // 10 + 1)      # the next multiple of ten above the largest value
    elif ccrmsd_limit is None:
        low, high = 0, 30
        broken_ccrmsd_axis(ax, "x", break_at=10)
        broken_ccrmsd_axis(ax, "y", break_at=10)
    else:
        low, high = 0, ccrmsd_limit                 # a dot beyond the limit is still drawn, outside the axes
        ax.set_xticks(range(high + 1))
        ax.set_yticks(range(high + 1))
    ax.plot([low, high], [low, high], color=GREY, linewidth=0.8, zorder=1)
    ax.set_xlim(low, high)
    ax.set_ylim(low, high)
    ax.set_aspect("equal")
    name = METRIC_LABEL[metric]
    ax.set_xlabel(f"{old_label},\n{name}")
    ax.set_ylabel(f"{new_label},\n{name}")


def modality_handles():
    """One legend entry per modality: its marker in its colour."""
    return [plt.Line2D([], [], marker=marker, linestyle="", markersize=6.5 if marker == "*" else 5, color=colour,
                       markeredgecolor="white", markeredgewidth=0.4, label=MODALITY_NAMES[modality])
            for modality, (colour, marker) in MODALITY_STYLE.items()]


def modality_legend(fig, y):
    """One strip with the eight modalities, centred at height y of the figure."""
    fig.legend(handles=modality_handles(), loc="center", bbox_to_anchor=(0.5, y), ncol=8,
               handletextpad=0.1, columnspacing=1.2)


def modality_legend_in_panel(ax, corner):
    """The eight modalities in a corner of one panel ("lower right", "upper right", ...).

    The legend has a white background, so it hides the part of the grey diagonal behind it.
    """
    legend = ax.legend(handles=modality_handles(), loc=corner, ncol=2, handletextpad=0.1, columnspacing=0.8,
                       borderaxespad=0.2, frameon=True, facecolor="white", edgecolor="none", framealpha=1)
    legend.set_zorder(10)


def panel_title(fig, ax, letter, title):
    """A bold letter and a title above the left panel of a hypothesis."""
    box = ax.get_position()
    fig.text(0.015, box.y1 + 0.025, letter, fontsize=9, fontweight="bold", va="bottom")
    fig.text(0.045, box.y1 + 0.025, title, fontsize=7.5, va="bottom")


def save(fig, here, name, data, paper_copy):
    """Write the data json, the pdf and the png next to the script, and copy the pdf into the paper."""
    data = {"made_on": str(date.today()), "source": "results/database/results.sqlite", **data}
    (here / f"{name}_data.json").write_text(json.dumps(data, indent=1))
    fig.savefig(here / f"{name}.pdf")
    fig.savefig(here / f"{name}.png")
    shutil.copy(here / f"{name}.pdf", paper_copy)
    print("wrote", here / f"{name}.png", "and", paper_copy)
