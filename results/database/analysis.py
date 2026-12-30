"""Look for patterns in results/database/results.sqlite.

    python analysis.py                 # every analysis below, printed and saved to analysis_report.txt
    python analysis.py prompt size     # only these (names are the keys of ANALYSES)

Needs pandas, numpy and scipy: /data/ccamp104/envs/csp-score-x86/bin/python on the login node.

The analyses, each a function that takes the open database and returns text:

    metrics     Which AtomBench metrics rank the runs the same way (Spearman correlation),
                and the principal components of the metrics: how many independent
                directions of quality there are, and what they follow.
    prompt      What adding the signal, or the space group, to the prompt changes. Every
                comparison is between two runs that differ in that one thing only.
    size        Whether a larger model of the same family is better (experiment_1).
    unusual     Runs that are far from what their model, modality and configuration
                predict together: candidates for a failed run or a real interaction.
    materials   Per test structure: how much of the error belongs to the structure and
                how much to the run, what makes a structure hard, and whether different
                runs fail on the same structures.
    signal_by_structure
                Per test structure: for which crystal systems and cell sizes the signal
                in the prompt helps.
    signals     Which signal helps the most, and under which conditions: for every
                modality, the effect of adding the signal with and without the space
                group, by model family, by model size, and as text or as an image.
                Every row sums up all the headline metrics.
    hypotheses  The questions of the paper, one table each: does the space group help,
                does the signal help, does one depend on the other, which signal is
                best, is text or vision better and does that depend on the modality or
                the space group, and how much the models differ.

Use it from Python as well:

    import analysis, database
    connection = database.open_database()
    runs = analysis.load_runs(connection)          # one row per run, one column per metric
    records = analysis.load_records(connection)    # one row per run and test structure
"""
import sys

import numpy as np
import pandas as pd
from scipy import stats

import database

REPORT_FILE = database.HERE / "analysis_report.txt"

# The metrics that the analyses look at, and whether a larger value is better.
METRICS = {
    "ccRMSD.value": False,
    "PDD.mean": False,
    "RMSE.AtomGen.match_rate_test_set": True,
    "RMSE.AtomGen.mean_crmse": False,
    "RMSE.strict.match_rate_test_set": True,
    "space_group.match_rate_test_set": True,
    "composition.match_rate_test_set": True,
    "MAE.average_mae.a": False,
    "MAE.average_mae.c": False,
    "MAE.average_mae.gamma": False,
    "KLD.a": False,
    "XRD.wasserstein.mean": False,
    "XRD.rwp.mean": False,
    "aligned.aligned_rmse.mean": False,
    "aligned.chamfer.mean": False,
    "aligned.sinkhorn.mean": False,
    "density.mean": False,
    "volume_per_atom.mean": False,
}
# The columns that say which run a row is. Two runs with the same values are the same setting.
SETTING = ["experiment", "model", "arm", "modality", "signal_in_prompt", "space_group_in_prompt"]


def load_runs(connection):
    """One row per run that has AtomBench metrics: its labels and one column per metric."""
    runs = pd.read_sql("SELECT * FROM runs WHERE atombench_metrics_written IS NOT NULL", connection)
    metrics = pd.read_sql("SELECT run_id, name, value FROM atombench_metrics", connection)
    wide = metrics.pivot(index="run_id", columns="name", values="value")
    runs = runs.merge(wide, left_on="run_id", right_index=True)
    runs["arm"] = runs["arm"].fillna("")
    return runs


def load_records(connection):
    """One row per run and test structure that was scored, with the labels of the run."""
    records = pd.read_sql(
        "SELECT run_id, material_id, crystal_system, target_space_group, target_volume, "
        "target_volume_per_atom, target_density, amd_distance, pdd_distance, matched, "
        "space_group_match, xrd_wasserstein FROM atombench_records WHERE status = 'scored'",
        connection)
    labels = pd.read_sql(
        "SELECT run_id, experiment, model, arm, modality, configuration, signal_in_prompt, "
        "space_group_in_prompt FROM runs", connection)
    records = records.merge(labels, on="run_id")
    records["arm"] = records["arm"].fillna("")
    records["atoms_in_cell"] = (records["target_volume"] / records["target_volume_per_atom"]).round()
    return records


def short(model):
    """unsloth/Qwen3-8B-unsloth-bnb-4bit -> Qwen3-8B"""
    return model.split("/")[-1].replace("-unsloth-bnb-4bit", "").replace("-bnb-4bit", "")


def table(frame, digits=3):
    return frame.to_string(float_format=lambda number: f"{number:.{digits}f}")


# ---------------------------------------------------------------------------------------
def metrics_analysis(connection):
    runs = load_runs(connection)
    names = list(METRICS)
    values = runs[names].dropna()
    lines = [f"{len(values)} runs with every metric of the list.\n"]

    # 1. Which metrics order the runs the same way.
    correlation = values.corr(method="spearman")
    with_ccrmsd = correlation["ccRMSD.value"].drop("ccRMSD.value").sort_values()
    lines.append("Spearman correlation of every metric with ccRMSD.value across runs "
                 "(near +1 or -1: the metric ranks the runs as ccRMSD does; near 0: it measures something else):")
    lines.append(table(with_ccrmsd.to_frame("correlation with ccRMSD")))
    # The modalities have different test sets, so the same correlation inside one modality.
    inside = pd.DataFrame({
        modality: group[names].corr(method="spearman")["ccRMSD.value"]
        for modality, group in runs.dropna(subset=names).groupby("modality")})
    inside["ccRMSD.median"] = runs[names + ["ccRMSD.median"]].corr(method="spearman")["ccRMSD.median"]
    lines.append("\nThe same correlation with ccRMSD.value among the runs of one modality only, and in the last "
                 "column the correlation with ccRMSD.median (the median AMD distance, which a few very bad "
                 "predictions do not move) across all runs:")
    lines.append(table(inside.drop("ccRMSD.value"), 2))
    pairs = [(abs(correlation.loc[a, b]), a, b) for i, a in enumerate(names) for b in names[i + 1:]]
    lines.append("\nThe 8 pairs of metrics that agree most (one of each pair adds little):")
    lines += [f"  {value:.3f}  {a}  and  {b}" for value, a, b in sorted(pairs, reverse=True)[:8]]
    lines.append("The 8 pairs of metrics that agree least:")
    lines += [f"  {value:.3f}  {a}  and  {b}" for value, a, b in sorted(pairs)[:8]]

    # 2. Principal components of the ranks, with every metric turned so that larger is better.
    ranks = values.rank()
    for name, larger_is_better in METRICS.items():
        if not larger_is_better:
            ranks[name] = -ranks[name]
    standard = (ranks - ranks.mean()) / ranks.std()
    _, singular, rows = np.linalg.svd(standard.to_numpy(), full_matrices=False)
    explained = singular ** 2 / (singular ** 2).sum()
    lines.append("\nPrincipal components of the metrics (ranks; every metric turned so that larger is better).")
    lines.append("Share of the variation between runs that each component holds: "
                 + ", ".join(f"{share:.1%}" for share in explained[:5]))
    loadings = pd.DataFrame(rows[:3].T, index=names, columns=["component 1", "component 2", "component 3"])
    lines.append("Weight of every metric in the first three components:")
    lines.append(table(loadings))

    # 3. What the components follow: share of each component's variation that one label explains.
    scores = pd.DataFrame(standard.to_numpy() @ rows[:3].T, index=values.index,
                          columns=loadings.columns).join(runs)
    explained_by = {}
    for label in ["experiment", "model", "modality", "configuration", "signal_in_prompt",
                  "space_group_in_prompt", "arm"]:
        explained_by[label] = {
            component: scores.groupby(label)[component].transform("mean").var() / scores[component].var()
            for component in loadings.columns}
    lines.append("\nShare of each component's variation between runs that one label explains by itself:")
    lines.append(table(pd.DataFrame(explained_by).T))
    return "\n".join(lines)


# ---------------------------------------------------------------------------------------
def paired_differences(runs, flag, metric):
    """Runs with the flag minus runs without it, for pairs equal in every other setting."""
    others = [column for column in SETTING if column != flag]
    with_flag = runs[runs[flag] == 1].set_index(others)[metric]
    without_flag = runs[runs[flag] == 0].set_index(others)[metric]
    return (with_flag - without_flag).dropna().rename("difference").reset_index()


def describe_differences(differences, larger_is_better):
    """Median difference, share of pairs that improved, and the p-value of a sign test."""
    values = differences[differences != 0]
    if len(values) == 0:
        return pd.Series({"pairs": len(differences), "median difference": 0.0, "share improved": np.nan, "p": np.nan})
    improved = int((values > 0).sum() if larger_is_better else (values < 0).sum())
    return pd.Series({
        "pairs": len(differences),
        "median difference": differences.median(),
        "share improved": improved / len(values),
        "p": stats.binomtest(improved, len(values)).pvalue,
    })


def prompt_analysis(connection):
    runs = load_runs(connection)
    lines = ["Each row compares pairs of runs that differ only in the one thing named. "
             "\"share improved\" is the share of pairs in which the run with it is better; "
             "p is a two-sided sign test.\n"]
    for flag, what in [("signal_in_prompt", "the signal"), ("space_group_in_prompt", "the space group")]:
        rows = {metric: describe_differences(paired_differences(runs, flag, metric)["difference"], better)
                for metric, better in METRICS.items()}
        lines.append(f"Adding {what} to the prompt, every metric, all pairs:")
        lines.append(table(pd.DataFrame(rows).T))
        for metric in ["ccRMSD.value", "RMSE.AtomGen.match_rate_test_set", "space_group.match_rate_test_set"]:
            differences = paired_differences(runs, flag, metric)
            for by in ["modality", "experiment", "arm", "model"]:
                groups = differences.groupby(by)["difference"].apply(
                    lambda group: describe_differences(group, METRICS[metric])).unstack()
                groups.index = [short(str(name)) for name in groups.index]
                lines.append(f"\nAdding {what}: change of {metric}, by {by}:")
                lines.append(table(groups.sort_values("median difference")))
        # Does the signal help more when the space group is absent (and the reverse)?
        other = "space_group_in_prompt" if flag == "signal_in_prompt" else "signal_in_prompt"
        differences = paired_differences(runs, flag, "ccRMSD.value")
        groups = differences.groupby(other)["difference"].apply(
            lambda group: describe_differences(group, False)).unstack()
        lines.append(f"\nAdding {what}: change of ccRMSD.value, by {other} (1 = the other is in the prompt too):")
        lines.append(table(groups))
        lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------------------
def size_analysis(connection):
    runs = load_runs(connection)
    runs = runs[runs["experiment"] == "experiment_1"]
    lines = ["experiment_1. For every model family, modality and configuration with at least 4 model "
             "sizes scored, the Spearman correlation of the metric with the number of parameters. "
             "The table gives the median of those correlations and how many are in the better direction.\n"]
    rows = []
    for metric, larger_is_better in METRICS.items():
        for model_class, family in runs.groupby("model_class"):
            correlations = []
            for _, group in family.groupby(["modality", "configuration"]):
                group = group.dropna(subset=[metric])
                if len(group) >= 4 and group[metric].nunique() > 1:
                    correlations.append(stats.spearmanr(group["parameters_billion"], group[metric])[0])
            correlations = np.array(correlations)
            better = (correlations > 0) if larger_is_better else (correlations < 0)
            rows.append({"metric": metric, "family": model_class, "settings": len(correlations),
                         "median correlation with size": np.median(correlations) if len(correlations) else np.nan,
                         "larger model better in": f"{int(better.sum())} of {len(correlations)}"})
    lines.append(pd.DataFrame(rows).to_string(index=False, float_format=lambda number: f"{number:.2f}"))

    lines.append("\nMedian ccRMSD.value over modalities, by model and configuration:")
    middle = runs.pivot_table(index=["model_class", "parameters_billion", "model"], columns="configuration",
                              values="ccRMSD.value", aggfunc="median")
    middle.index = [f"{short(model)} ({size}B)" for _, size, model in middle.index]
    lines.append(table(middle))
    lines.append("\nMedian RMSE.AtomGen.match_rate_test_set over modalities, by model and configuration:")
    middle = runs.pivot_table(index=["model_class", "parameters_billion", "model"], columns="configuration",
                              values="RMSE.AtomGen.match_rate_test_set", aggfunc="median")
    middle.index = [f"{short(model)} ({size}B)" for _, size, model in middle.index]
    lines.append(table(middle))
    return "\n".join(lines)


# ---------------------------------------------------------------------------------------
def unusual_analysis(connection):
    runs = load_runs(connection)
    lines = ["For each experiment, log(ccRMSD.value) is fitted by least squares as a sum of one number "
             "per model (and arm), one per modality and one per configuration. The runs below are the "
             "furthest from that sum. \"ratio\" is the run's ccRMSD divided by the fitted one: above 1 the "
             "run is worse than its model, modality and configuration predict, below 1 it is better.\n"]
    for experiment, group in runs.groupby("experiment"):
        group = group.dropna(subset=["ccRMSD.value"]).copy()
        group["who"] = group["model"].map(short) + " " + group["arm"]
        design = pd.get_dummies(group[["who", "modality", "configuration"]], dtype=float)
        target = np.log(group["ccRMSD.value"].to_numpy())
        coefficients = np.linalg.lstsq(design.to_numpy(), target, rcond=None)[0]
        fitted = design.to_numpy() @ coefficients
        group["ratio"] = np.exp(target - fitted)
        explained = 1 - ((target - fitted) ** 2).sum() / ((target - target.mean()) ** 2).sum()
        lines.append(f"{experiment}: {len(group)} runs; the sum explains {explained:.1%} of the variation "
                     "of log(ccRMSD). What is left is interaction between the three, and noise.")
        # How much each of the three explains by itself.
        for label in ["who", "modality", "configuration"]:
            alone = pd.Series(target, index=group.index).groupby(group[label]).transform("mean")
            share = 1 - ((target - alone) ** 2).sum() / ((target - target.mean()) ** 2).sum()
            lines.append(f"  {label} alone explains {share:.1%}")
        columns = ["who", "modality", "configuration", "ccRMSD.value", "ratio"]
        order = group.assign(distance=np.abs(np.log(group["ratio"]))).sort_values("distance", ascending=False)
        lines.append(order[columns].head(12).to_string(index=False, float_format=lambda number: f"{number:.3f}"))
        lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------------------
def materials_analysis(connection):
    records = load_records(connection)
    records = records.dropna(subset=["amd_distance"])
    records["log_error"] = np.log(records["amd_distance"].clip(lower=1e-6))
    lines = ["Per test structure. The error is the AMD distance between prediction and target "
             "(the quantity that ccRMSD averages); its logarithm is used.\n"]

    # 1. Does the error belong to the structure or to the run?
    rows = []
    for modality, group in records.groupby("modality"):
        total = group["log_error"].var()
        by_structure = group.groupby("material_id")["log_error"].transform("mean").var() / total
        by_run = group.groupby("run_id")["log_error"].transform("mean").var() / total
        rows.append({"modality": modality, "runs": group["run_id"].nunique(),
                     "structures": group["material_id"].nunique(),
                     "share explained by the structure": by_structure, "share explained by the run": by_run})
    lines.append("Share of the variation of the error over all (run, structure) pairs of one modality that "
                 "is explained by which structure it is, and by which run it is:")
    lines.append(pd.DataFrame(rows).to_string(index=False, float_format=lambda number: f"{number:.3f}"))

    # 2. What makes a structure hard. One row per structure: its mean error over runs.
    structures = records.groupby(["modality", "material_id"]).agg(
        mean_log_error=("log_error", "mean"), match_rate=("matched", "mean"),
        atoms_in_cell=("atoms_in_cell", "first"), volume_per_atom=("target_volume_per_atom", "first"),
        density=("target_density", "first"), space_group=("target_space_group", "first"),
        crystal_system=("crystal_system", "first")).reset_index()
    lines.append("\nSpearman correlation, over structures, of the mean error of a structure with its properties "
                 "(positive: the larger the property, the harder the structure):")
    rows = {}
    for modality, group in structures.groupby("modality"):
        rows[modality] = {name: stats.spearmanr(group[name], group["mean_log_error"], nan_policy="omit")[0]
                          for name in ["atoms_in_cell", "volume_per_atom", "density", "space_group"]}
    lines.append(table(pd.DataFrame(rows).T, 2))
    lines.append("\nMedian AMD distance (Angstrom) of all predictions, by crystal system and modality:")
    lines.append(table(records.pivot_table(index="crystal_system", columns="modality", values="amd_distance",
                                           aggfunc="median")))
    lines.append("\nShare of predictions that StructureMatcher matches, by crystal system and modality:")
    lines.append(table(records.pivot_table(index="crystal_system", columns="modality", values="matched",
                                           aggfunc="mean")))
    lines.append("\nMedian AMD distance (Angstrom) by number of atoms in the target cell (all modalities):")
    bins = pd.cut(records["atoms_in_cell"], [0, 2, 4, 6, 10, 20, 40, 1000])
    lines.append(table(records.groupby(bins, observed=True).agg(
        predictions=("amd_distance", "size"), median_amd_distance=("amd_distance", "median"),
        match_rate=("matched", "mean"))))

    # 3. Do runs fail on the same structures? Correlation between the errors of two runs
    #    of one modality over the structures, averaged over pairs of runs of three kinds.
    lines.append("\nDo two runs have their large errors on the same structures? Mean Spearman correlation "
                 "between the per-structure errors of two runs of the same modality:")
    rows = []
    labels = records.drop_duplicates("run_id").set_index("run_id")
    for modality, group in records.groupby("modality"):
        errors = group.pivot_table(index="material_id", columns="run_id", values="log_error")
        correlation = errors.corr(method="spearman", min_periods=100)
        kinds = {"same model, other configuration": [], "other model, same configuration": [],
                 "other model, other configuration": []}
        ids = list(correlation.columns)
        for i, first in enumerate(ids):
            for second in ids[i + 1:]:
                value = correlation.loc[first, second]
                if np.isnan(value):
                    continue
                same_model = (labels.loc[first, "model"], labels.loc[first, "arm"]) == \
                             (labels.loc[second, "model"], labels.loc[second, "arm"])
                same_configuration = labels.loc[first, "configuration"] == labels.loc[second, "configuration"]
                if same_model and not same_configuration:
                    kinds["same model, other configuration"].append(value)
                elif same_configuration and not same_model:
                    kinds["other model, same configuration"].append(value)
                elif not same_model:
                    kinds["other model, other configuration"].append(value)
        rows.append({"modality": modality, **{kind: np.mean(values) if values else np.nan
                                              for kind, values in kinds.items()}})
    lines.append(pd.DataFrame(rows).to_string(index=False, float_format=lambda number: f"{number:.3f}"))
    return "\n".join(lines)


# ---------------------------------------------------------------------------------------
def signal_by_structure_analysis(connection):
    records = load_records(connection).dropna(subset=["amd_distance"])
    keys = ["experiment", "model", "arm", "modality", "space_group_in_prompt", "material_id"]
    columns = keys + ["amd_distance", "matched", "crystal_system", "atoms_in_cell"]
    with_signal = records[records["signal_in_prompt"] == 1][columns]
    without_signal = records[records["signal_in_prompt"] == 0][keys + ["amd_distance", "matched"]]
    pairs = with_signal.merge(without_signal, on=keys, suffixes=("_with", "_without"))
    pairs["change"] = pairs["amd_distance_with"] - pairs["amd_distance_without"]
    pairs["better"] = pairs["change"] < 0
    pairs["worse"] = pairs["change"] > 0
    pairs["match_change"] = pairs["matched_with"] - pairs["matched_without"]
    lines = [f"{len(pairs)} pairs of predictions for the same test structure by the same model, the same "
             "modality and the same space-group setting, one with the signal in the prompt and one without. "
             "\"change\" is the AMD distance with the signal minus without (negative: the signal helps).\n"]

    def summary(by):
        return pairs.groupby(by, observed=True).agg(
            pairs=("change", "size"), median_change=("change", "median"), mean_change=("change", "mean"),
            share_better=("better", "mean"), share_worse=("worse", "mean"),
            match_rate_change=("match_change", "mean"))

    lines.append("By modality:")
    lines.append(table(summary("modality")))
    lines.append("\nBy crystal system:")
    lines.append(table(summary("crystal_system")))
    lines.append("\nBy number of atoms in the target cell:")
    lines.append(table(summary(pd.cut(pairs["atoms_in_cell"], [0, 2, 4, 6, 10, 20, 40, 1000]))))
    lines.append("\nBy whether the space group is in both prompts:")
    lines.append(table(summary("space_group_in_prompt")))
    lines.append("\nMean change of the AMD distance (Angstrom), by crystal system and modality:")
    lines.append(table(pairs.pivot_table(index="crystal_system", columns="modality", values="change",
                                         aggfunc="mean")))
    # Is the benefit in the structures that are hard without the signal?
    hardness = pd.qcut(pairs["amd_distance_without"], 5, duplicates="drop")
    lines.append("\nBy the AMD distance without the signal, in five equal groups (part of this trend is "
                 "regression to the mean: a prediction that is bad by chance is better on a second try):")
    lines.append(table(summary(hardness)))
    return "\n".join(lines)

# ---------------------------------------------------------------------------------------
# The metrics that the hypotheses analysis reports: every kind of metric of AtomBench, and
# whether a larger value is better. Where AtomBench gives a mean and a median, both are
# here, because a few very bad predictions move a mean and not a median.
HEADLINE = {
    # distance between invariants of the two crystals (Angstrom)
    "ccRMSD.value": False,           # root mean square of the AMD distances
    "ccRMSD.median": False,          # median AMD distance
    "PDD.mean": False,
    "PDD.median": False,
    # shares of the test set
    "RMSE.AtomGen.match_rate_test_set": True,     # StructureMatcher, tolerances of the literature
    "RMSE.strict.match_rate_test_set": True,      # StructureMatcher, default tolerances of pymatgen
    "space_group.match_rate_test_set": True,
    "composition.match_rate_test_set": True,
    # displacement of the atoms in the structures that StructureMatcher matched
    "RMSE.AtomGen.mean_cartesian_rms_angstrom": False,
    # lattice parameters: mean absolute error, and divergence between the two distributions
    "MAE.average_mae.a": False, "MAE.average_mae.b": False, "MAE.average_mae.c": False,
    "MAE.average_mae.alpha": False, "MAE.average_mae.beta": False, "MAE.average_mae.gamma": False,
    "KLD.a": False, "KLD.b": False, "KLD.c": False,
    "KLD.alpha": False, "KLD.beta": False, "KLD.gamma": False,
    # simulated powder X-ray diffraction patterns
    "XRD.wasserstein.mean": False, "XRD.wasserstein.median": False,
    "XRD.rwp.mean": False, "XRD.rwp.median": False,
    # atoms of the prediction rotated and shifted onto the target
    "aligned.aligned_rmse.median": False, "aligned.chamfer.median": False,
    "aligned.hausdorff.median": False, "aligned.sinkhorn.median": False,
    "aligned.matched_fraction.mean": True,        # share of the target atoms that were paired
    # absolute errors of the density and of the volume per atom
    "density.mean": False, "density.median": False,
    "volume_per_atom.mean": False, "volume_per_atom.median": False,
}


def compare(runs, column, new, old, same, metric):
    """metric of the runs with column == new, minus the runs with column == old, for pairs equal in `same`."""
    first = runs[runs[column] == new].set_index(same)[metric]
    second = runs[runs[column] == old].set_index(same)[metric]
    return (first - second).dropna().rename("difference").reset_index()


def headline_table(runs, column, new, old, same, by=None):
    """The paired change from old to new of every headline metric.

    Without `by`: one row per metric with the median difference, the share of pairs that
    improved and the p-value. With `by`: one column per value of `by`, and in every cell
    the median difference, the percentage of pairs that improved, and * if p < 0.05.
    The first row gives the number of pairs.
    """
    rows = {}
    for metric, larger_is_better in HEADLINE.items():
        differences = compare(runs, column, new, old, same, metric)
        if by is None:
            rows[metric] = describe_differences(differences["difference"], larger_is_better)
            continue
        rows.setdefault("pairs", {})
        rows[metric] = {}
        for value, group in differences.groupby(by):
            result = describe_differences(group["difference"], larger_is_better)
            star = "*" if result["p"] < 0.05 else " "
            share = "  - " if np.isnan(result["share improved"]) else f"{result['share improved']:4.0%}"
            rows["pairs"][short(str(value))] = str(int(result["pairs"]))
            rows[metric][short(str(value))] = f"{result['median difference']:+.3f} {share}{star}"
    if by is None:
        return table(pd.DataFrame(rows).T)
    return pd.DataFrame(rows).T.fillna("").to_string()


def hypotheses_analysis(connection):
    runs = load_runs(connection)
    runs["family"] = runs["model_class"].fillna(runs["pair"])     # qwen3, gemma-3, or the pair of experiment_3
    text_runs = runs[runs["arm"] != "vlm_image"]                  # the signal as text (all of experiment_1 too)
    lines = ["Every comparison is between two runs that are equal in everything except the one thing named. "
             "\"median difference\" is new minus old. \"share improved\" is the share of pairs in which the "
             "new run is better (ties left out); p is a two-sided sign test. In a table with one column per group, a cell is: median difference, percentage of pairs that improved, and * if p < 0.05. The runs that give the signal as "
             "an image are used only in questions 5 and 6.\n"]

    without = lambda flag: [column for column in SETTING if column != flag]

    lines.append("1. DOES THE SPACE GROUP HELP? Prompt with the space group minus prompt without it:")
    lines.append(headline_table(text_runs, "space_group_in_prompt", 1, 0, without("space_group_in_prompt")))

    lines.append("\n2. DOES THE SIGNAL HELP? Prompt with the signal (as text) minus prompt without it:")
    lines.append(headline_table(text_runs, "signal_in_prompt", 1, 0, without("signal_in_prompt")))

    lines.append("\n3. DOES ONE DEPEND ON THE OTHER?")
    lines.append("Effect of the signal, by whether the space group is in both prompts (0 or 1):")
    lines.append(headline_table(text_runs, "signal_in_prompt", 1, 0, without("signal_in_prompt"),
                                by="space_group_in_prompt"))
    lines.append("Effect of the space group, by whether the signal is in both prompts (0 or 1):")
    lines.append(headline_table(text_runs, "space_group_in_prompt", 1, 0, without("space_group_in_prompt"),
                                by="signal_in_prompt"))
    lines.append("Interaction, for every model and modality with all four configurations scored: "
                 "(effect of the signal with the space group) minus (effect of the signal without it). "
                 "Here \"share improved\" is the share of settings in which the signal helps MORE with the space group:")
    rows = {}
    for metric, larger_is_better in HEADLINE.items():
        four = text_runs.pivot_table(index=["experiment", "model", "arm", "modality"], columns="configuration",
                                     values=metric).dropna()
        interaction = (four["formula_signal_spg"] - four["formula_spg"]) - (four["formula_signal"] - four["formula"])
        rows[metric] = describe_differences(interaction, larger_is_better)
    lines.append(table(pd.DataFrame(rows).T))

    lines.append("\n4. WHICH SIGNAL IS THE BEST? The modalities have different test sets, so the comparison is "
                 "the paired effect of adding each signal (as text), by modality:")
    lines.append(headline_table(text_runs, "signal_in_prompt", 1, 0, without("signal_in_prompt"), by="modality"))

    lines.append("\n5. IS TEXT OR VISION BETTER? (experiment_3)")
    three = runs[runs["experiment"] == "experiment_3"]
    same = ["pair", "modality", "configuration"]
    lines.append("5a. The same vision-language model, signal as an image minus signal as text (vlm_image - vlm_text). "
                 "Negative ccRMSD difference: the image is better:")
    lines.append(headline_table(three, "arm", "vlm_image", "vlm_text", same))
    lines.append("5b. Vision-language model with the image minus the language model of the pair with text "
                 "(vlm_image - llm_text):")
    lines.append(headline_table(three, "arm", "vlm_image", "llm_text", same))
    lines.append("5c. Vision-language model minus the language model of the pair, both with text "
                 "(vlm_text - llm_text): what the change of model costs by itself:")
    lines.append(headline_table(three, "arm", "vlm_text", "llm_text", same))

    lines.append("\n6. DOES TEXT VERSUS VISION DEPEND ON THE SPACE GROUP, THE MODALITY OR THE MODEL? "
                 "(vlm_image - vlm_text; a run with the signal as an image always has the signal, "
                 "so there is no comparison without the signal)")
    for by in ["configuration", "modality", "pair"]:
        lines.append(f"by {by}:")
        lines.append(headline_table(three, "arm", "vlm_image", "vlm_text", same, by=by))

    lines.append("\n7. HOW MUCH DO THE MODELS DIFFER?")
    lines.append("Median over modalities and configurations, by model (signal as text):")
    levels = text_runs.groupby(["experiment", "family", "model"])[list(HEADLINE)].median()
    levels.insert(0, "runs", text_runs.groupby(["experiment", "family", "model"]).size())
    for experiment in ["experiment_1", "experiment_3"]:
        part = levels.loc[experiment]
        part.index = [short(model) for _, model in part.index]
        lines.append(f"{experiment}:")
        lines.append(table(part.T))
    lines.append("\nEffect of the space group, by model family (qwen3 and gemma-3 are experiment_1; "
                 "qwen, llama and mistral are the pairs of experiment_3):")
    lines.append(headline_table(text_runs, "space_group_in_prompt", 1, 0,
                                without("space_group_in_prompt") + ["family"], by="family"))
    lines.append("Effect of the signal, by model family:")
    lines.append(headline_table(text_runs, "signal_in_prompt", 1, 0,
                                without("signal_in_prompt") + ["family"], by="family"))
    lines.append("Do the families differ in these effects? Kruskal-Wallis test over the families "
                 "(a small p: the effect is not the same in every family):")
    rows = {}
    for flag in ["space_group_in_prompt", "signal_in_prompt"]:
        for metric in HEADLINE:
            differences = compare(text_runs, flag, 1, 0, without(flag) + ["family"], metric)
            groups = [group["difference"].to_numpy() for _, group in differences.groupby("family") if len(group) >= 4]
            rows[(flag, metric)] = {"families": len(groups), "p": stats.kruskal(*groups).pvalue}
    lines.append(table(pd.DataFrame(rows).T))
    lines.append("\nexperiment_1, qwen3 minus gemma-3 at the nearest sizes, same modality and configuration "
                 "(Qwen3-4B minus gemma-3-4b-it, 4.0 against 4.3 billion parameters):")
    near = runs[runs["model"].map(short).isin(["Qwen3-4B", "gemma-3-4b-it"])]
    lines.append(headline_table(near, "model_class", "qwen3", "gemma-3", ["modality", "configuration"]))
    return "\n".join(lines)

# ---------------------------------------------------------------------------------------
# The metrics shown one by one in the signals analysis (the counts use every headline metric).
SHOWN = ["ccRMSD.median", "RMSE.AtomGen.match_rate_test_set", "MAE.average_mae.a",
         "MAE.average_mae.gamma", "XRD.wasserstein.median", "volume_per_atom.median"]


def signal_row(with_signal, without_signal, same):
    """Sum up the paired effect of the signal over every headline metric.

    with_signal and without_signal are tables of runs; pairs are runs equal in `same`.
    Returns None if there are fewer than 2 pairs.
    """
    first = with_signal.set_index(same)
    second = without_signal.set_index(same)
    row, shares, better, worse = {}, [], 0, 0
    for metric, larger_is_better in HEADLINE.items():
        result = describe_differences((first[metric] - second[metric]).dropna(), larger_is_better)
        if result["pairs"] < 2:
            return None
        row["pairs"] = int(result["pairs"])
        if not np.isnan(result["share improved"]):
            shares.append(result["share improved"])
            better += result["p"] < 0.05 and result["share improved"] > 0.5
            worse += result["p"] < 0.05 and result["share improved"] < 0.5
        if metric in SHOWN:
            star = "*" if result["p"] < 0.05 else " "
            row[metric.replace("RMSE.AtomGen.", "").replace("MAE.average_", "")] = \
                f"{result['median difference']:+.3f} {result['share improved']:4.0%}{star}"
    # Over the metrics: the mean share of pairs that improved, and how many metrics are
    # significantly better and significantly worse (sign test, p < 0.05).
    return {"pairs": row.pop("pairs"), "mean share improved": f"{np.mean(shares):.0%}",
            "metrics better": int(better), "metrics worse": int(worse), **row}


def signals_analysis(connection):
    runs = load_runs(connection)
    text_runs = runs[runs["arm"] != "vlm_image"]
    same = [column for column in SETTING if column != "signal_in_prompt"]
    small = text_runs["parameters_billion"] < 2
    conditions = {
        "all runs, signal as text": text_runs,
        "space group absent": text_runs[text_runs["space_group_in_prompt"] == 0],
        "space group present": text_runs[text_runs["space_group_in_prompt"] == 1],
        "experiment_1 qwen3": text_runs[text_runs["model_class"] == "qwen3"],
        "experiment_1 gemma-3": text_runs[text_runs["model_class"] == "gemma-3"],
        "experiment_1 below 2 billion parameters": text_runs[(text_runs["experiment"] == "experiment_1") & small],
        "experiment_1 4 billion parameters and more": text_runs[(text_runs["experiment"] == "experiment_1") & ~small],
        "experiment_3 language models": text_runs[text_runs["arm"] == "llm_text"],
        "experiment_3 vision-language models, signal as text": text_runs[text_runs["arm"] == "vlm_text"],
    }
    lines = [f"Effect of adding the signal to the prompt, over all {len(HEADLINE)} headline metrics. Each row compares "
             "pairs of runs equal in everything but the signal. \"mean share improved\" is the share of pairs in "
             "which the run with the signal is better, averaged over the metrics (50%: no effect). \"metrics better\" "
             "and \"metrics worse\" count the metrics with a significant change (sign test, p < 0.05; with fewer "
             "than 6 pairs no metric can be significant). The other cells are: median difference, percentage of "
             "pairs that improved, * if p < 0.05. In the last condition the run with the signal is the "
             "vision-language model with the signal as an image, and the run without is the same model without signal.\n"]
    image = runs[runs["arm"] == "vlm_image"]
    no_signal = runs[(runs["arm"] == "vlm_text") & (runs["signal_in_prompt"] == 0)]
    table_rows = {}
    for modality in sorted(runs["modality"].unique()):
        for name, part in conditions.items():
            part = part[part["modality"] == modality]
            row = signal_row(part[part["signal_in_prompt"] == 1], part[part["signal_in_prompt"] == 0], same)
            if row:
                table_rows[(modality, name)] = row
        row = signal_row(image[image["modality"] == modality], no_signal[no_signal["modality"] == modality],
                         ["pair", "modality", "space_group_in_prompt"])
        if row:
            table_rows[(modality, "experiment_3 vision-language models, signal as an image")] = row
    lines.append(pd.DataFrame(table_rows).T.to_string())

    lines.append("\nThe same for all modalities together:")
    rows = {}
    for name, part in conditions.items():
        rows[name] = signal_row(part[part["signal_in_prompt"] == 1], part[part["signal_in_prompt"] == 0], same)
    rows["experiment_3 vision-language models, signal as an image"] = signal_row(
        image, no_signal, ["pair", "modality", "space_group_in_prompt"])
    lines.append(pd.DataFrame(rows).T.to_string())
    return "\n".join(lines)


ANALYSES = {
    "signals": signals_analysis,
    "hypotheses": hypotheses_analysis,
    "metrics": metrics_analysis,
    "prompt": prompt_analysis,
    "size": size_analysis,
    "unusual": unusual_analysis,
    "materials": materials_analysis,
    "signal_by_structure": signal_by_structure_analysis,
}


def main():
    which = sys.argv[1:] or list(ANALYSES)
    connection = database.open_database()
    count = connection.execute(
        "SELECT COUNT(*) FROM runs WHERE atombench_metrics_written IS NOT NULL").fetchone()[0]
    report = [f"Analysis of {database.DATABASE_FILE.name}: {count} runs with AtomBench metrics.\n"]
    for name in which:
        report.append("=" * 100 + f"\n{name}\n" + "=" * 100)
        report.append(ANALYSES[name](connection))
        report.append("")
    connection.close()
    text = "\n".join(report)
    print(text)
    if not sys.argv[1:]:      # only a complete report replaces the saved one
        REPORT_FILE.write_text(text + "\n")
        print(f"saved: {REPORT_FILE}")


if __name__ == "__main__":
    main()
