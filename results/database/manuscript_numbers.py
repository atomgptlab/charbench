"""Compute every number that the text of the manuscript quotes about EXP1 and EXP2.

    conda activate atomgpt && python manuscript_numbers.py

Reads results.sqlite through hypothesis_pairs.py and writes manuscript_numbers.json next to
this script. The tables and Figure 3 are made from the same pairs (make_hypothesis_tables.py
and ../figure_3_hypotheses/make_figure_3.py), so the text, the tables and the figure agree.
"""
import json
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

import hypothesis_pairs

HERE = Path(__file__).resolve().parent


def pair_numbers(pairs):
    """For one set of pairs: how often the new run is better, and the medians, for each metric."""
    numbers = {"pairs": len(pairs)}
    for metric, larger_is_better in hypothesis_pairs.LARGER_IS_BETTER.items():
        complete = pairs.dropna(subset=[metric + "_old", metric + "_new"])
        difference = complete[metric + "_new"] - complete[metric + "_old"]
        new_better = (difference > 0) if larger_is_better else (difference < 0)
        old_better = (difference < 0) if larger_is_better else (difference > 0)
        numbers[metric] = {
            "pairs_with_value": len(complete),
            "new_better": int(new_better.sum()),
            "old_better": int(old_better.sum()),
            "median_old": round(float(complete[metric + "_old"].median()), 3),
            "median_new": round(float(complete[metric + "_new"].median()), 3),
            "median_difference": round(float(difference.median()), 3),
        }
    return numbers


def main():
    runs = hypothesis_pairs.load_runs()
    numbers = {"scored_runs": {experiment: int(count) for experiment, count in runs["experiment"].value_counts().items()},
               "runs_with_ccrmsd_above_15": int((runs["ccrmsd"] > 15).sum())}

    # Question 1: experimental input as text (old) or as an image (new), same vision model.
    numbers["question_1_text_or_image"] = pair_numbers(hypothesis_pairs.text_or_image_pairs(runs))

    # Question 2: the two size ladders of EXP1.
    ladders = hypothesis_pairs.size_ladder_runs(runs)
    numbers["question_2_model_size"] = {}
    for model_class in ["qwen3", "gemma-3"]:
        ladder = ladders[ladders["model_class"] == model_class]
        entry = {"runs": len(ladder), "models": sorted(ladder["parameters_billion"].unique().tolist())}
        for metric in hypothesis_pairs.METRICS:
            scored = ladder.dropna(subset=[metric])
            rho, p_value = spearmanr(scored["parameters_billion"], scored[metric])
            slope, _ = np.polyfit(np.log10(scored["parameters_billion"]), scored[metric], 1)
            entry[metric] = {"spearman": round(float(rho), 3), "p_value": float(f"{p_value:.3g}"),
                             "change_per_tenfold_increase_of_parameters": round(float(slope), 3)}
        numbers["question_2_model_size"][model_class] = entry

    # Question 3: prompt without (old) and with (new) the space group.
    space_group = hypothesis_pairs.space_group_pairs(runs)
    entry = pair_numbers(space_group)
    raised = (space_group["match_difference"] > 0).groupby(space_group["modality"]).mean()
    entry["smallest_share_of_pairs_of_a_dataset_with_higher_match"] = {"modality": raised.idxmin(), "share": round(float(raised.min()), 3)}
    entry["median_ccrmsd_difference"] = round(float(space_group["ccrmsd_difference"].median()), 3)
    numbers["question_3_space_group"] = entry

    # Question 4: prompt without (old) and with (new) the experimental input, per dataset.
    with_input = hypothesis_pairs.signal_pairs(runs)
    qwen3 = set(ladders[ladders["model_class"] == "qwen3"]["model"])
    of_qwen3_ladder = with_input[(with_input["experiment"] == hypothesis_pairs.SIZE_LADDERS) & with_input["model"].isin(qwen3)]
    numbers["question_4_experimental_input"] = {
        "all_models": {"pairs": len(with_input),
                       **{modality: pair_numbers(with_input[with_input["modality"] == modality])
                          for modality in hypothesis_pairs.MODALITY_NAMES}},
        "qwen3_size_ladder": {"pairs": len(of_qwen3_ladder),
                              **{modality: pair_numbers(of_qwen3_ladder[of_qwen3_ladder["modality"] == modality])
                                 for modality in hypothesis_pairs.MODALITY_NAMES}},
    }

    (HERE / "manuscript_numbers.json").write_text(json.dumps(numbers, indent=1) + "\n")
    print(json.dumps(numbers, indent=1))


if __name__ == "__main__":
    main()
