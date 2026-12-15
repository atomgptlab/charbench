"""Figure 3: the four hypotheses of the paper in one figure (EXP1 and EXP2 of the manuscript).

Two rows of four small panels, lettered a to h. Every hypothesis has two panels side by
side: the percentage of test structures matched by StructureMatcher on the left and
ccRMSD on the right.

    a, b  Hypothesis 1, text or image (EXP2). One dot per pair of runs of the same vision
          model that are equal in modality and prompt, where one run received the
          experimental input as text (horizontal axis) and the other as an image
          (vertical axis). A dot on the grey diagonal has the same value both ways.
    c, d  Hypothesis 2, model size (EXP1). A heat map of the change in the metric (the
          difference from the median of the runs of the same size ladder, dataset and
          prompt) against the number of
          parameters, made as a sum of Gaussians with one Gaussian per run of the two
          size ladders, and drawn like the heat maps of Figure 2. The pale line is the
          mean of the heat map at each parameter count.
    e, f  Hypothesis 3, the space group. One dot per pair of runs that are equal in
          everything except the space group: the run without the space group on the
          horizontal axis, the run with it on the vertical axis.
    g, h  Hypothesis 4, which experimental input helps most. One box-and-whisker plot per
          modality, of the pairs of runs of every model of EXP1 and EXP2 that are equal in
          everything except the experimental input. The value of a pair is the metric
          with the experimental input minus the metric without it. The box runs from the
          first to the third quartile, the black line in it is the median, the whiskers
          reach the furthest pair within 1.5 times the length of the box, and the pairs
          beyond are drawn as dots. The rows are sorted by the median change in the
          percentage of structures matched.

A second, small figure for the supplementary information holds the same two
box-and-whisker panels for SUPPLEMENT_MODEL.

Reads   ../database/results.sqlite   (through ../database/hypothesis_pairs.py)
Writes  figure_3_hypotheses_data.json           the numbers behind every dot, cell and box
        figure_3_hypotheses.pdf and .png        the figure
        figure_3_panels_ab.png, _cd, _ef, _gh   each pair of panels alone, for slides
        ../../paper/figures/fig_hypotheses.pdf  the copy that main.tex includes
        figure_3_supplement_data.json, figure_3_supplement.pdf and .png
        ../../paper/figures/fig_hypotheses_gemma.pdf   the copy that si.tex includes

Run:    conda activate atomgpt && python make_figure_3.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "database"))

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.transforms import Bbox

import hypothesis_pairs
import hypothesis_plots
from hypothesis_pairs import MODALITY_NAMES
from hypothesis_plots import GREY, INK

PAPER_COPY = HERE.parents[1] / "paper" / "figures" / "fig_hypotheses.pdf"
SUPPLEMENT_COPY = HERE.parents[1] / "paper" / "figures" / "fig_hypotheses_gemma.pdf"

# The two size ladders of EXP1: (model_class in the database, name in the figure)
LADDERS = [("qwen3", "Qwen3"), ("gemma-3", "Gemma-3")]
MARKER_SIZE = 7          # area of a dot in the scatter panels
PANEL_SCALE = 1.2        # every panel is enlarged by this factor about its own centre

# The heat map of the model size is a sum of Gaussians, one per run of the two size ladders
# (every prompt and every modality of EXP1). The width (standard deviation) of a Gaussian:
# along the parameter count in powers of ten, along the percentage of structures matched
# in percentage points, and along ccRMSD in Angstrom (between -1 and +1 Angstrom).
HEAT_MAP_WIDTH = {"parameters": 0.20, "match": 1.5, "ccrmsd": 0.06}
HEAT_MAP_GAMMA = 0.7     # below 1, the fainter parts of the heat map are brighter
HEAT_MAP_GRID = 200      # the heat map has this many pixels along each axis

# The box-and-whisker figure of the supplementary information shows the pairs of runs of this model of EXP1.
SUPPLEMENT_MODEL = "unsloth/gemma-3-4b-it-unsloth-bnb-4bit"     # in the supplementary information
BOX_COLOUR = "#bcd6f5"

# The layout, in inches. The panels are first laid out on a sheet of BASE_WIDTH by BASE_HEIGHT
# and then moved: the top row up by ROW_GAP and the fourth column left by COLUMN_4_SHIFT.
# TOP_TRIM is cut from the top edge, where a legend strip used to be.
BASE_WIDTH, BASE_HEIGHT = 7.2, 4.0
ROW_GAP = 0.2            # extra space between the two rows of panels
COLUMN_4_SHIFT = 0.12    # how far the fourth column is moved towards the third
TOP_TRIM = 0.12
WIDTH = BASE_WIDTH - COLUMN_4_SHIFT
# Where the figure is cut into the four pairs of panels, as fractions of its width and height.
# The left pairs end at LEFT_PAIRS_END and the right pairs start at RIGHT_PAIRS_START, so that no label is cut.
LEFT_PAIRS_END, RIGHT_PAIRS_START, PAIR_SPLIT_Y = 0.5165, 0.5160, 0.516
HEIGHT = BASE_HEIGHT + ROW_GAP - TOP_TRIM


def best_fit_lines(ladder_runs):
    """For each size ladder and metric: least squares of the metric against the logarithm of the parameter count.

    The lines are not drawn. Their slopes go into the data file, because the caption quotes them.
    """
    fits = {}
    for model_class, _ in LADDERS:
        family = ladder_runs[ladder_runs["model_class"] == model_class]
        for metric in ["match", "ccrmsd"]:
            slope, intercept = np.polyfit(np.log10(family["parameters_billion"]), family[metric], 1)
            fits[f"{model_class}_{metric}"] = {"slope_per_tenfold_increase": slope, "intercept_at_one_billion": intercept}
    return fits


def squeeze_large(values):
    """Leave values between -1 and +1 as they are, and compress larger ones logarithmically.

    A value of 10 lands at 1.4 and a value of 30 at about 1.6, so that the few runs with a
    very large ccRMSD still fit on the axis.
    """
    values = np.asarray(values, dtype=float)
    size = np.maximum(np.abs(values), 1)
    return np.where(np.abs(values) <= 1, values, np.sign(values) * (1 + 0.4 * np.log10(size)))


def heat_map_panel(ax, ladder_runs, metric):
    """A heat map of the change in the metric against the parameter count, made as a sum of Gaussians.

    Runs of different datasets and prompts differ much more than runs of different model
    sizes. To show the trend with the model size, every run is therefore drawn as its
    difference from the median of the runs of the same size ladder, dataset and prompt.

    Every run of the two size ladders adds one Gaussian, centred on its parameter count
    and on this difference, and the Gaussians are summed. Every model has the same total
    weight, so a model with fewer scored runs is not fainter. The heat map uses the colour
    map of the heat maps of Figure 2 (results/figure_2_data_overview/make_figure_2.py),
    and the pale line marks the mean: at each parameter count, the mean position along
    the vertical axis weighted by the sum of Gaussians. The ccRMSD axis is linear between
    -1 and +1 Angstrom and compressed beyond, so that the few very large values are not cut off.
    """
    setting = ["model_class", "modality", "configuration"]
    difference = (ladder_runs[metric] - ladder_runs.groupby(setting)[metric].transform("median")).to_numpy()
    weight = (1 / ladder_runs.groupby("model")[metric].transform("count")).to_numpy()
    x_runs = np.log10(ladder_runs["parameters_billion"].to_numpy())
    x_low, x_high = np.log10(0.2), np.log10(18)
    if metric == "match":
        y_runs = difference
        y_high = 5 * (np.abs(difference).max() // 5 + 1)
        y_low = -y_high
    else:
        y_runs = squeeze_large(difference)
        y_low, y_high = -1.3, float(squeeze_large(30))
    x_grid = np.linspace(x_low, x_high, HEAT_MAP_GRID)
    y_grid = np.linspace(y_low, y_high, HEAT_MAP_GRID)
    # One row per run: the Gaussian of the run along the horizontal and along the vertical axis.
    along_x = np.exp(-0.5 * ((x_grid[None, :] - x_runs[:, None]) / HEAT_MAP_WIDTH["parameters"]) ** 2)
    along_y = np.exp(-0.5 * ((y_grid[None, :] - y_runs[:, None]) / HEAT_MAP_WIDTH[metric]) ** 2)
    total = along_y.T @ (along_x * weight[:, None])     # the sum over the runs; rows = vertical axis, columns = horizontal axis
    # The colour follows the sum raised to the power HEAT_MAP_GAMMA, which brings out the fainter parts.
    ax.imshow(total ** HEAT_MAP_GAMMA, origin="lower", aspect="auto", extent=[x_low, x_high, y_low, y_high], cmap="magma")
    # Thin contour lines at four levels of the sum, and one small pale dot per run.
    ax.contour(x_grid, y_grid, total, levels=total.max() * np.array([0.15, 0.35, 0.60, 0.85]),
               colors="white", linewidths=0.3, alpha=0.45)
    ax.scatter(x_runs, y_runs, s=1.2, color="white", alpha=0.45, linewidths=0, zorder=3)
    mean_line = (total * y_grid[:, None]).sum(axis=0) / total.sum(axis=0)
    ax.plot(x_grid, mean_line, color="#7fe0d0", linewidth=0.8)
    ax.set_xticks(np.log10([0.3, 1, 3, 10]), ["0.3", "1", "3", "10"])
    ax.set_xlabel("Model parameters\n(billions)")
    if metric == "match":
        ax.set_ylabel("Δ structures matched (%)")
    else:
        ax.set_yticks(squeeze_large([-1, 0, 1, 10]), ["−1", "0", "1", "10"])
        ax.set_ylabel("Δ ccRMSD (Å)")
    for side in ["top", "right"]:
        ax.spines[side].set_visible(True)          # a full frame, as in Figure 2
    return difference


def brightness_legend(ax):
    """A small strip in the upper left of a heat map that says what the brightness means."""
    strip = ax.inset_axes([0.06, 0.90, 0.34, 0.035])
    strip.imshow(np.linspace(0, 1, 100)[None, :], aspect="auto", cmap="magma", extent=[0, 1, 0, 1])
    strip.set_xticks([])
    strip.set_yticks([])
    for side in strip.spines.values():
        side.set_visible(True)
        side.set_color("white")
        side.set_linewidth(0.3)
    labels = dict(transform=strip.transAxes, va="top", fontsize=4.3, color="white")
    strip.text(0, -0.5, "few", ha="left", **labels)
    strip.text(1, -0.5, "many runs", ha="right", **labels)


def difference_panel(ax, pairs, metric, order):
    """One box-and-whisker plot per modality (in `order`, first at the top), of new minus old."""
    for row, modality in enumerate(order):
        differences = pairs[pairs["modality"] == modality][metric + "_difference"]
        if len(differences) == 0:
            ax.text(0, row, "No data", ha="center", va="center", color=GREY)
            continue
        ax.boxplot(differences, positions=[row], vert=False, widths=0.6, patch_artist=True, zorder=3,
                   boxprops=dict(facecolor=BOX_COLOUR, edgecolor=INK, linewidth=0.5),
                   medianprops=dict(color=INK, linewidth=1.1),
                   whiskerprops=dict(color=INK, linewidth=0.5), capprops=dict(color=INK, linewidth=0.5),
                   flierprops=dict(marker="o", markersize=1.8, markerfacecolor=INK, markeredgecolor="none", alpha=0.6))
    ax.axvline(0, color=GREY, linewidth=0.6, zorder=1)
    ax.set_yticks(range(len(order)), [MODALITY_NAMES[modality] for modality in order])
    ax.set_ylim(len(order) - 0.4, -0.6)
    ax.tick_params(axis="y", length=0)
    largest = pairs[metric + "_difference"].abs().max()
    if metric == "match":
        limit = 5 * (largest // 5 + 1)
        ax.set_xlabel("Δ structures matched (%)")
    else:
        # Linear between -1 and +1 Angstrom and logarithmic beyond, because a few pairs change by more than 1.
        ax.set_xscale("symlog", linthresh=1, linscale=1.2)
        limit = 3 if largest < 3 else 30
        outer = 2 if limit == 3 else 10             # the tick beyond 1 Angstrom on each side
        ax.set_xticks([-outer, -1, 0, 1, outer], [f"−{outer}", "−1", "0", "1", f"{outer}"])
        ax.minorticks_off()
        ax.set_xlabel("Δ ccRMSD (Å)")
    ax.set_xlim(-limit, limit)                    # wide enough that no dot is cut off


def modality_order(pairs):
    """The modalities, from the one whose experimental input raises the match rate most to the one that raises it least."""
    medians = pairs.groupby("modality")["match_difference"].median()
    return sorted(MODALITY_NAMES, key=lambda modality: -medians.get(modality, -np.inf))


def letter(fig, ax, text, title=""):
    """A bold panel letter above the upper left corner of a panel, with an optional title after it."""
    box = ax.get_position()
    width, height = fig.get_size_inches()
    fig.text(box.x0 - 0.40 / width, box.y1 + 0.08 / height, text, fontsize=8, fontweight="bold", va="bottom")
    fig.text(box.x0 - 0.24 / width, box.y1 + 0.08 / height, title, fontsize=6.5, va="bottom")


def box_key(fig, ax):
    """A small drawing above the panel `ax` that says what the parts of a box-and-whisker plot mean."""
    box = ax.get_position()
    width, height = fig.get_size_inches()
    key = fig.add_axes([box.x0 + 0.10 / width, box.y1 + 0.03 / height, 1.15 / width, 0.26 / height])
    key.set_xlim(0, 1)
    key.set_ylim(0, 1)
    key.axis("off")
    key.plot([0.12, 0.66], [0.5, 0.5], color=INK, linewidth=0.5)                       # the whiskers
    for end in [0.12, 0.66]:
        key.plot([end, end], [0.36, 0.64], color=INK, linewidth=0.5)
    key.add_patch(plt.Rectangle((0.28, 0.30), 0.22, 0.40, facecolor=BOX_COLOUR, edgecolor=INK, linewidth=0.5, zorder=3))
    key.plot([0.39, 0.39], [0.30, 0.70], color=INK, linewidth=1.1, zorder=4)           # the median
    key.plot([0.80], [0.5], marker="o", markersize=1.8, color=INK, alpha=0.6, linestyle="")
    labels = dict(fontsize=4.3, ha="center", color=INK)
    key.text(0.39, 0.80, "median", va="bottom", **labels)
    key.text(0.39, 0.18, "quartiles", va="top", **labels)
    key.text(0.66, 0.80, "1.5 × IQR", va="bottom", **labels)
    key.text(0.84, 0.18, "pair beyond", va="top", **labels)


def small_type():
    """The type sizes of a figure with eight small panels."""
    hypothesis_plots.style()
    plt.rcParams.update({"font.size": 6, "axes.labelsize": 6, "xtick.labelsize": 5.5, "ytick.labelsize": 5.5,
                         "legend.fontsize": 5.5, "xtick.major.size": 2.5, "ytick.major.size": 2.5,
                         "xtick.major.pad": 2, "ytick.major.pad": 2, "axes.labelpad": 2})


def main():
    small_type()
    runs = hypothesis_pairs.load_runs()
    image_pairs = hypothesis_pairs.text_or_image_pairs(runs)
    ladder_runs = hypothesis_pairs.size_ladder_runs(runs)
    space_group = hypothesis_pairs.space_group_pairs(runs)
    all_input_pairs = hypothesis_pairs.signal_pairs(runs)
    # Panels g, h: the pairs of every model of EXP1 and EXP2, with the experimental input as text or as an image.
    input_pairs = all_input_pairs
    order = modality_order(input_pairs)

    fig, axes = plt.subplots(2, 4, figsize=(WIDTH, HEIGHT))
    fig.subplots_adjust(left=0.085, right=0.985, bottom=0.14, top=0.875, hspace=0.72, wspace=0.62)
    for row in range(2):
        for column in range(4):
            box = axes[row, column].get_position()         # as fractions of the base sheet
            # Enlarge the panel about its own centre, so the gaps between the panels shrink.
            width, height = PANEL_SCALE * box.width * BASE_WIDTH, PANEL_SCALE * box.height * BASE_HEIGHT
            left = (box.x0 + box.width / 2) * BASE_WIDTH - width / 2
            bottom = (box.y0 + box.height / 2) * BASE_HEIGHT - height / 2
            if row == 0:
                bottom += ROW_GAP
            if column == 3:
                left -= COLUMN_4_SHIFT
            axes[row, column].set_position([left / WIDTH, bottom / HEIGHT, width / WIDTH, height / HEIGHT])
    for column, metric in enumerate(["match", "ccrmsd"]):
        hypothesis_plots.pair_scatter(axes[0, column], image_pairs, metric, "Text input", "Image input",
                                      ccrmsd_limit=3, marker_size=MARKER_SIZE)
        heat_map_panel(axes[0, column + 2], ladder_runs, metric)
        hypothesis_plots.pair_scatter(axes[1, column], space_group, metric, "Without space group", "With space group",
                                      marker_size=MARKER_SIZE)
        difference_panel(axes[1, column + 2], input_pairs, metric, order)
    axes[1, 3].set_yticklabels([])
    handles = [plt.Line2D([], [], marker=marker, linestyle="", markersize=4.5 if marker == "*" else 3.5, color=colour,
                          markeredgecolor="white", markeredgewidth=0.3, label=MODALITY_NAMES[modality])
               for modality in MODALITY_NAMES
               for colour, marker in [hypothesis_plots.MODALITY_STYLE[modality]]]
    # The legend of the modalities is in the empty upper left of the match-rate panel of a, without a frame.
    # Its entries are in the order of the dataset table of the paper, read down the first column and then down the second.
    axes[0, 0].legend(handles=handles, loc="upper left", ncol=2, fontsize=5, handlelength=1, handletextpad=0,
                      columnspacing=0.3, labelspacing=0.3, borderaxespad=0.3, frameon=False)
    letter(fig, axes[0, 0], "a", "Text input or image input")
    letter(fig, axes[0, 1], "b")
    brightness_legend(axes[0, 2])
    letter(fig, axes[0, 2], "c", "Number of model parameters")
    letter(fig, axes[0, 3], "d")
    letter(fig, axes[1, 0], "e", "Space group added to the prompt")
    letter(fig, axes[1, 1], "f")
    letter(fig, axes[1, 2], "g", "Experimental input added")
    letter(fig, axes[1, 3], "h")

    columns = ["model", "parameters_billion", "modality", "configuration", "match", "ccrmsd"]
    data = {"ab_text_or_image_pairs": image_pairs.to_dict("records"),
            "cd_heat_map_gaussian_widths": HEAT_MAP_WIDTH,
            "cd_size_ladder_runs": ladder_runs[columns].to_dict("records"),
            "size_ladder_lines_of_best_fit": best_fit_lines(ladder_runs),
            "ef_space_group_pairs": space_group.to_dict("records"),
            "gh_models": "every model of EXP1 and EXP2",
            "gh_experimental_input_pairs": input_pairs.to_dict("records"), "gh_modality_order": order}
    hypothesis_plots.save(fig, HERE, "figure_3_hypotheses", data, PAPER_COPY)
    # Each pair of panels as its own picture, cut from the same figure (for slides).
    left_end, right_start, split_y = LEFT_PAIRS_END * WIDTH, RIGHT_PAIRS_START * WIDTH, PAIR_SPLIT_Y * HEIGHT    # in inches
    corners = {"ab": (0, split_y, left_end, HEIGHT), "cd": (right_start, split_y, WIDTH, HEIGHT),
               "ef": (0, 0, left_end, split_y), "gh": (right_start, 0, WIDTH, split_y)}
    for letters, (left, bottom, right, top) in corners.items():
        fig.savefig(HERE / f"figure_3_panels_{letters}.png", dpi=600,
                    bbox_inches=Bbox.from_extents(left, bottom, right, top))
    supplement_figure(all_input_pairs[all_input_pairs["model"] == SUPPLEMENT_MODEL])


def supplement_figure(input_pairs):
    """The two box-and-whisker panels alone, for the model of the supplementary information."""
    order = modality_order(input_pairs)
    fig, axes = plt.subplots(1, 2, figsize=(3.6, 2.1))
    fig.subplots_adjust(left=0.16, right=0.97, bottom=0.23, top=0.80, wspace=0.42)
    difference_panel(axes[0], input_pairs, "match", order)
    difference_panel(axes[1], input_pairs, "ccrmsd", order)
    axes[1].set_yticklabels([])
    letter(fig, axes[0], "a", "Experimental input added")
    axes[0].text(0.02, 0.03, "Gemma-3-4B", transform=axes[0].transAxes, va="bottom", fontsize=5)
    letter(fig, axes[1], "b")
    data = {"model": SUPPLEMENT_MODEL, "experimental_input_pairs": input_pairs.to_dict("records"),
            "modality_order": order}
    hypothesis_plots.save(fig, HERE, "figure_3_supplement", data, SUPPLEMENT_COPY)


if __name__ == "__main__":
    main()
