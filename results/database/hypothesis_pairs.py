"""The pairs of runs behind the four hypotheses of the paper, from results.sqlite.

Used by results/figure_3_model_hypotheses/make_figure_3.py,
results/figure_4_prompt_hypotheses/make_figure_4.py and make_hypothesis_tables.py, so
that the figures and the tables show the same numbers.

Three metrics are kept for every run:

    match     percentage of test structures matched by StructureMatcher
              (RMSE.AtomGen.match_rate_test_set of AtomBench, times 100)
    rmsd      root mean squared displacement of StructureMatcher in Angstrom, averaged over
              the matched structures (RMSE.AtomGen.mean_cartesian_rms_angstrom of AtomBench);
              a run without any matched structure has no value
    ccrmsd    ccRMSD in Angstrom (ccRMSD.value of AtomBench), with no prediction excluded

A "pair" is two runs that are equal in everything except the one thing a hypothesis asks
about. Every function below returns one row per pair with the columns match_old,
match_new, rmsd_old, rmsd_new, ccrmsd_old and ccrmsd_new, where "new" is the run with the thing added.

    hypothesis 1   text_or_image_pairs     old: signal as text, new: signal as an image
    hypothesis 2   size_ladder_runs        no pairs: one row per run of the size ladders
    hypothesis 3   space_group_pairs       old: without the space group, new: with it
    hypothesis 4   signal_pairs            old: without the signal, new: with it

Runs that are not scored yet are left out, so the scripts can be run again as runs finish.
"""
import pandas as pd

import database

METRICS = {"match": "RMSE.AtomGen.match_rate_test_set",
           "rmsd": "RMSE.AtomGen.mean_cartesian_rms_angstrom",
           "ccrmsd": "ccRMSD.value"}
LARGER_IS_BETTER = {"match": True, "rmsd": False, "ccrmsd": False}

# The modalities in the order of the dataset table of the paper, and the name of each.
MODALITY_NAMES = {"nqr": "NQR", "ir": "IR", "raman": "Raman", "ins": "INS",
                  "uvvis": "UV-Vis", "edos": "eDOS", "xrd": "XRD", "stem": "STEM"}

# The database names the experiments after their directories. The paper numbers them differently.
SIZE_LADDERS = "experiment_1"       # EXP1 of the paper
TEXT_AND_VISION = "experiment_3"    # EXP2 of the paper


def load_runs():
    """One row per scored run of EXP1 and EXP2: its labels, match (%) and ccrmsd (Angstrom)."""
    connection = database.open_database()
    runs = pd.read_sql("SELECT * FROM runs WHERE atombench_metrics_written IS NOT NULL", connection)
    runs = runs[runs["experiment"].isin([SIZE_LADDERS, TEXT_AND_VISION])]
    for short_name, metric in METRICS.items():
        values = pd.read_sql("SELECT run_id, value FROM atombench_metrics WHERE name = ?", connection,
                             params=[metric]).set_index("run_id")["value"]
        runs[short_name] = runs["run_id"].map(values)
    runs["match"] = 100 * runs["match"]
    runs["arm"] = runs["arm"].fillna("")              # EXP1 has no arm
    return runs.dropna(subset=["match", "ccrmsd"])


def make_pairs(old_runs, new_runs, same):
    """Join the old and the new runs that are equal in the columns `same`."""
    columns = same + list(METRICS)
    pairs = old_runs[columns].merge(new_runs[columns], on=same, suffixes=("_old", "_new"))
    for metric in METRICS:
        pairs[metric + "_difference"] = pairs[metric + "_new"] - pairs[metric + "_old"]
    return pairs


def text_or_image_pairs(runs):
    """Hypothesis 1: the same vision model, with the signal as text (old) and as an image (new)."""
    as_text = runs[runs["arm"] == "vlm_text"]
    as_image = runs[runs["arm"] == "vlm_image"]
    return make_pairs(as_text, as_image, ["model", "modality", "configuration"])


def size_ladder_runs(runs):
    """Hypothesis 2: the runs of the two size ladders (Qwen3 and Gemma-3) of EXP1."""
    return runs[runs["experiment"] == SIZE_LADDERS]


def space_group_pairs(runs):
    """Hypothesis 3: prompt without the space group (old) and with it (new)."""
    same = ["experiment", "model", "arm", "modality", "signal_in_prompt"]
    return make_pairs(runs[runs["space_group_in_prompt"] == 0], runs[runs["space_group_in_prompt"] == 1], same)


def signal_pairs(runs):
    """Hypothesis 4: prompt without the signal (old) and with it (new).

    The column "signal_as" says how the new run received the signal. For "image", the
    new run is a vision model given the image, and the old run is the same vision model
    without a signal.
    """
    same = ["experiment", "model", "modality", "space_group_in_prompt"]
    without = runs[runs["signal_in_prompt"] == 0]
    with_signal = runs[runs["signal_in_prompt"] == 1]
    as_text = make_pairs(without, with_signal[with_signal["arm"] != "vlm_image"], same + ["arm"])
    as_image = make_pairs(without[without["arm"] == "vlm_text"], with_signal[with_signal["arm"] == "vlm_image"], same)
    return pd.concat([as_text.assign(signal_as="text"), as_image.assign(signal_as="image")], ignore_index=True)


def summary(pairs, metric):
    """Number of pairs, how many improved, and the median difference (new minus old) of one metric."""
    differences = pairs[metric + "_difference"]
    improved = (differences > 0) if LARGER_IS_BETTER[metric] else (differences < 0)
    return {"pairs": len(pairs), "improved": int(improved.sum()),
            "median_difference": float(differences.median()) if len(pairs) else None}
