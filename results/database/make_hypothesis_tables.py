"""Write the summary table of the results of EXP1 and EXP2 from results.sqlite.

    conda activate atomgpt && python make_hypothesis_tables.py

Writes into paper/paper/tables/:

    appendix_hypotheses.tex    supplementary information: two rows per comparison, one per
                               setting. Every row gives the number of population evaluations
                               it averages over, and the mean and the median of each metric
                               over them.

The two short tables of the main text that this script also wrote until 2026-12-23
(main_parameter_count.tex and main_hypotheses.tex) were removed from the manuscript on that day
(decision 126 in DECISIONS.md); the code that wrote them is in the git history.

The comparisons:
    hypothesis 1   experimental input as text and as an image, same vision model
    hypothesis 3   without and with the space group in the prompt
    hypothesis 4   without and with the experimental input, for each dataset

All rows use the pairs of hypothesis_pairs.py, so both settings of a comparison average over
the same models, datasets and prompts. The StructureMatcher RMSD of a run is an average over
its matched structures, so a pair enters the RMSD columns only if both of its runs have at
least one matched structure.
"""
import hypothesis_pairs

TABLES = hypothesis_pairs.database.REPO / "paper" / "paper" / "tables"

MODALITY_NAMES = {**hypothesis_pairs.MODALITY_NAMES, "uvvis": "UV--Vis"}     # LaTeX dash

# The metrics in the order of the table columns: (metric, digits printed, larger is better)
METRICS = [("match", 1, True), ("rmsd", 3, False), ("ccrmsd", 2, False)]


def values_of(pairs, metric, which):
    """The values of one metric in the old or the new runs of the pairs that have the metric in both runs."""
    complete = pairs.dropna(subset=[metric + "_old", metric + "_new"])
    return complete[f"{metric}_{which}"]


def full_rows(first, old_name, new_name, pairs, bold_new_only=False):
    """The two rows of one comparison in the full table: the new runs, then the old runs.

    The better value of each column is bold, unless the two values are equal as printed.
    With bold_new_only, a better value is bold only if it belongs to the new runs.
    """
    rows = [[first, new_name, str(len(pairs))], ["", old_name, str(len(pairs))]]
    for metric, digits, larger_is_better in METRICS:
        for statistic in ["mean", "median"]:
            new = f"{getattr(values_of(pairs, metric, 'new'), statistic)():.{digits}f}"
            old = f"{getattr(values_of(pairs, metric, 'old'), statistic)():.{digits}f}"
            new_wins = float(new) > float(old) if larger_is_better else float(new) < float(old)
            old_wins = float(old) > float(new) if larger_is_better else float(old) < float(new)
            rows[0].append(rf"\textbf{{{new}}}" if new_wins else new)
            rows[1].append(rf"\textbf{{{old}}}" if old_wins and not bold_new_only else old)
    return [" & ".join(row) + r" \\" for row in rows]


def comparisons(runs):
    """The comparisons of hypotheses 3, 1 and 4, in the order of the tables.

    The datasets of hypothesis 4 are ordered by the change in the median ccRMSD when the
    experimental input is added, largest improvement first.
    """
    space_group = hypothesis_pairs.space_group_pairs(runs)
    encoding = hypothesis_pairs.text_or_image_pairs(runs)
    with_input = hypothesis_pairs.signal_pairs(runs)
    medians = with_input.groupby("modality")[["ccrmsd_old", "ccrmsd_new"]].median()
    order = (medians["ccrmsd_new"] - medians["ccrmsd_old"]).sort_values().index
    datasets = [(modality, with_input[with_input["modality"] == modality]) for modality in order]
    return space_group, encoding, datasets


def write_full_table(runs):
    space_group, encoding, datasets = comparisons(runs)
    lines = [
        r"\begin{tabular}{llrrrrrrr}",
        r" & & & \multicolumn{2}{c}{Match (\%)} & \multicolumn{2}{c}{RMSD (\AA)} & \multicolumn{2}{c}{ccRMSD (\AA)} \\",
        r"\cmidrule(lr){4-5} \cmidrule(lr){6-7} \cmidrule(lr){8-9}",
        r" & & $n$ & Mean & Median & Mean & Median & Mean & Median \\",
        r"\midrule",
    ]
    lines += full_rows("Space group in the prompt", "without", "with", space_group)
    lines.append(r"\midrule")
    lines += full_rows("Experimental input as", "text", "image", encoding)
    # The dataset names are indented, and a thin, indented line separates the datasets, so the full lines still mark the hypotheses.
    lines += [r"\midrule", r"\multicolumn{9}{l}{Experimental input in the prompt} \\"]
    for i, (modality, pairs) in enumerate(datasets):
        if i > 0:
            lines.append(r"\cmidrule(l{1em}r){1-9}")
        lines += full_rows(r"\hspace{1em}" + MODALITY_NAMES[modality], "without", "with", pairs, bold_new_only=True)
    lines += [r"\bottomrule", r"\end{tabular}"]
    (TABLES / "appendix_hypotheses.tex").write_text("\n".join(lines) + "\n")
    print("wrote", TABLES / "appendix_hypotheses.tex")


def main():
    runs = hypothesis_pairs.load_runs()
    write_full_table(runs)


if __name__ == "__main__":
    main()
