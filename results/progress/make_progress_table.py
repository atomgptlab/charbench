"""Write the small supplementary table of the runs of each experiment from PROGRESS.md.

    python make_progress_table.py        # standard library only

Reads the three tables "model | complete runs" of PROGRESS.md (one per experiment), which
make_progress_page.py writes, and writes paper/tables/appendix_progress.tex. Each row is one
model of one experiment, with the form of the experimental input and the number of complete runs.
"""
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PROGRESS = REPO / "PROGRESS.md"
TABLE = REPO / "paper" / "tables" / "appendix_progress.tex"

# Heading of the section of PROGRESS.md -> name of the experiment in the manuscript
SECTIONS = {"## EXP1: model size ladders": "EXP1",
            "## EXP2: vision versus text": "EXP2",
            "## EXP3: error histograms from sampled structures": "EXP3"}
# How PROGRESS.md describes the input of an EXP2 model -> how the table says it
INPUT_NAMES = {"text model, signal as text": "text", "vision model, signal as text": "text",
               "vision model, signal as an image": "image"}


def model_name(directory_name):
    """'Qwen3-4B-unsloth-bnb-4bit' -> 'Qwen3-4B'."""
    for ending in ["-unsloth-bnb-4bit", "-bnb-4bit"]:
        directory_name = directory_name.replace(ending, "")
    return directory_name


def read_rows():
    """One (experiment, model, input, complete, planned) per row of the three tables."""
    rows, experiment = [], None
    for line in PROGRESS.read_text().split("\n"):
        if line.startswith("## "):
            experiment = SECTIONS.get(line.strip())
        elif experiment and line.startswith("| ") and " of " in line and not line.startswith("| information"):
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            complete, planned = cells[-1].split(" of ")
            experimental_input = INPUT_NAMES[cells[1]] if len(cells) == 3 else "text"
            rows.append((experiment, model_name(cells[0]), experimental_input, int(complete), int(planned)))
        elif line.startswith("### "):
            experiment = None          # the tables of the single models follow; they are not read
    return rows


def main():
    rows = read_rows()
    lines = [r"\begin{tabular}{lllr}", r"\toprule",
             r"Experiment & Model & Experimental input as & Complete runs \\", r"\midrule"]
    for experiment in ["EXP1", "EXP2", "EXP3"]:
        of_experiment = [row for row in rows if row[0] == experiment]
        for _, model, experimental_input, complete, planned in of_experiment:
            lines.append(f"{experiment} & {model} & {experimental_input} & {complete} of {planned}" + r" \\")
        complete = sum(row[3] for row in of_experiment)
        planned = sum(row[4] for row in of_experiment)
        lines.append(f"{experiment} & all models &  & {complete} of {planned}" + r" \\")
        lines.append(r"\midrule" if experiment != "EXP3" else r"\bottomrule")
    lines.append(r"\end{tabular}")
    TABLE.write_text("\n".join(lines) + "\n")
    print(f"wrote {TABLE} with {len(rows)} models")


if __name__ == "__main__":
    main()
