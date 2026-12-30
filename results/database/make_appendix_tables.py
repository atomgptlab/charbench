"""Write the two long supplementary tables with every population evaluation from results.sqlite.

    conda activate atomgpt && python make_appendix_tables.py

Writes into paper/paper/tables/:

    appendix_exp1.tex   every AtomBench metric of every population evaluation of EXP1
                        (results/experiment_1): 9 models x 4 prompt constructors x 8 datasets
    appendix_exp2.tex   every AtomBench metric of every population evaluation of EXP2
                        (results/experiment_3): 3 encoding pairs, experimental input as text
                        or as an image

Each row is one run. The metrics come from the table atombench_metrics of the database. The sizes
of the splits come from config.json in the directory of the run, and the number of training steps
comes from run/outputs/early_stopping in the directory of the run (see training_steps below).
The captions and the columns Train/Test/Val and Steps are wrapped in \\added{...}, which prints text
in red for review.
"""
import json
import sqlite3

import database

TABLES = database.REPO / "paper" / "paper" / "tables"
DATABASE = database.REPO / "results" / "database" / "results.sqlite"

MODALITIES = ["nqr", "ir", "raman", "ins", "uvvis", "edos", "xrd", "stem"]
MODALITY_NAMES = {"nqr": "NQR", "ir": "IR", "raman": "Raman", "ins": "INS", "uvvis": "UV--Vis",
                  "edos": "eDOS", "xrd": "XRD", "stem": "STEM"}

# The prompt constructors of the manuscript: c_{gx}, g = space group, x = experimental input.
CONFIGURATIONS = ["formula", "formula_spg", "formula_signal", "formula_signal_spg"]
PROMPT_NAMES = {"formula": "$c_{00}$", "formula_spg": "$c_{10}$",
                "formula_signal": "$c_{01}$", "formula_signal_spg": "$c_{11}$"}
IMAGE_PROMPT_NAMES = {"formula_signal": r"$c^{\text{vis}}_{01}$", "formula_signal_spg": r"$c^{\text{vis}}_{11}$"}

MODEL_CLASSES = ["qwen3", "gemma-3"]                 # the two size ladders of EXP1
PAIRS = ["qwen", "llama", "mistral"]                 # the three encoding pairs of EXP2
ARMS = ["llm_text", "vlm_text", "vlm_image"]
ARM_NAMES = {"llm_text": "text", "vlm_text": "text", "vlm_image": "image"}

LATTICE = ["a", "b", "c", "alpha", "beta", "gamma"]

# The metric columns: (name in the database, digits printed; None means a count)
COLUMNS = ([("counts.by_status.scored", None), ("ccRMSD.value", 2),
            ("RMSE.AtomGen.mean_cartesian_rms_angstrom", 2), ("RMSE.AtomGen.n_matched", None)]
           + [(f"MAE.average_mae.{name}", 2) for name in ["a", "b", "c"]]
           + [(f"MAE.average_mae.{name}", 1) for name in ["alpha", "beta", "gamma"]]
           + [(f"KLD.{name}", 3) for name in LATTICE])

COLUMN_NAMES = (r"\added{Train/Test/Val} & \added{Steps} & $N_{\text{scored}}$ & ccRMSD & RMSD & $N_{\text{match}}$ & "
                r"$a$ & $b$ & $c$ & $\alpha$ & $\beta$ & $\gamma$ & "
                r"$a$ & $b$ & $c$ & $\alpha$ & $\beta$ & $\gamma$")
# The line above the column names: which columns are mean absolute errors and which are divergences.
COLUMN_GROUPS = r"\multicolumn{6}{c}{MAE} & \multicolumn{6}{c}{KLD}"

METRICS_TEXT = (r"No. numbers the rows. Train/Test/Val gives the numbers of training, test and validation structures. Steps is the number of "
                r"training steps of the model that generated the test predictions, which is the model with the lowest "
                r"ccRMSD among the validation checks during training. $N_{\text{scored}}$ is the number of predictions "
                r"that parse as a crystal and are scored. ccRMSD and the \textit{pymatgen StructureMatcher} root mean "
                r"squared displacement (RMSD, averaged over the $N_{\text{match}}$ matched structures) are in \AA{}. "
                r"MAE is the mean absolute error of each lattice parameter (\AA{} for $a$, $b$, $c$ and degrees for "
                r"$\alpha$, $\beta$, $\gamma$), and KLD is the Kullback--Leibler divergence between the predicted and "
                r"target histograms of that lattice parameter. A hyphen marks a value that does not exist, which "
                r"happens for RMSD when no structure is matched.")
CAPTION_EXP1 = (r"\textbf{AtomBench metrics of every population evaluation of EXP1.} Each row is one combination of "
                r"a model of the two size ladders, a prompt constructor $c_{gx}$ ($g$ states whether the space group "
                r"is in the prompt, and $x$ states whether the experimental input is in the prompt) and a dataset. "
                + METRICS_TEXT)
CAPTION_EXP2 = (r"\textbf{AtomBench metrics of every population evaluation of EXP2.} Each row is one combination of "
                r"a model of the three encoding pairs, the way in which the experimental input is given (as text or "
                r"as an image), a prompt constructor and a dataset. " + METRICS_TEXT)


def model_name(repo_id):
    """'unsloth/Qwen3-4B-unsloth-bnb-4bit' -> 'Qwen3-4B'."""
    name = repo_id.split("/")[-1]
    for ending in ["-unsloth-bnb-4bit", "-bnb-4bit"]:
        name = name.replace(ending, "")
    return name


def show(value, digits):
    """A number for a table cell; a hyphen if there is no number."""
    if value is None:
        return "--"
    if digits is None:
        return f"{int(round(value)):,}".replace(",", "{,}")
    return f"{value:.{digits}f}"


def split_sizes(run):
    """The sizes of the training, test and validation splits, for example '8,769/1,097/1,096'."""
    config = json.loads((database.REPO / run["run_directory"] / "config.json").read_text())
    assert config["num_test"] == run["metrics"]["counts.n_test"], run["run_directory"]
    return "/".join(show(config[name], None) for name in ["num_train", "num_test", "num_val"])


def training_steps(run):
    """The number of training steps of the model that generated the test predictions; None if it is not recorded.

    AtomGPT checks the model on validation structures during training and writes the structures of each
    check to early_stopping/step_<steps>.csv. The model of the best check is saved in
    early_stopping/best_model and generates the test predictions. state.json names the step of that check.
    """
    folder = database.REPO / run["run_directory"] / "run" / "outputs" / "early_stopping"
    if not (folder / "state.json").exists():
        return None
    steps = json.loads((folder / "state.json").read_text())["best_step"]
    if steps is None or not (folder / f"step_{steps:07d}.csv").exists():
        return None
    return steps


def read_runs(connection, experiment):
    """Every run of one experiment as a dictionary, with its metrics under the key 'metrics'."""
    connection.row_factory = sqlite3.Row
    runs = [dict(row) for row in connection.execute("SELECT * FROM runs WHERE experiment = ?", (experiment,))]
    for run in runs:
        rows = connection.execute("SELECT name, value FROM atombench_metrics WHERE run_id = ?", (run["run_id"],))
        run["metrics"] = dict(rows.fetchall())
        assert run["metrics"], f"run without metrics: {run['run_directory']}"
    return runs


def number_cells(run):
    """The split sizes, the training steps and every metric of one run."""
    metrics = [show(run["metrics"].get(name), digits) for name, digits in COLUMNS]
    added = [r"\added{" + cell + "}" for cell in [split_sizes(run), show(training_steps(run), None)]]
    return " & ".join(added + metrics)


def start_of_table(leading_names, label, caption):
    leading = len(leading_names)
    first_lines = [
        # The first column numbers the rows; 2 stands for the columns of the split sizes and of the steps.
        r"\begin{longtable}{r" + "l" * leading + "r" * (2 + len(COLUMNS)) + "}",
        r"\caption{\added{" + caption + r"}}\label{" + label + r"} \\",
    ]
    # The caption and the label stand on the first page only; the column names repeat on every page.
    column_names = [
        r"\toprule",
        " & " * (1 + leading + 6) + COLUMN_GROUPS + r" \\",
        r"\added{No.} & " + " & ".join(leading_names) + " & " + COLUMN_NAMES + r" \\",
        r"\midrule",
    ]
    return first_lines + column_names + [r"\endfirsthead"] + column_names + [r"\endhead", r"\bottomrule", r"\endfoot"]


def write_table(name, lines, number_of_runs):
    (TABLES / name).write_text("\n".join(lines) + "\n")
    print(f"wrote {TABLES / name} with {number_of_runs} runs")


def appendix_exp1(runs):
    """Rows in the order: size ladder, model size, prompt constructor, dataset. A rule separates the models."""
    runs = sorted(runs, key=lambda run: (MODEL_CLASSES.index(run["model_class"]), run["parameters_billion"],
                                         CONFIGURATIONS.index(run["configuration"]),
                                         MODALITIES.index(run["modality"])))
    lines = start_of_table(["Model", "Prompt", "Dataset"], "tab:appendix_exp1", CAPTION_EXP1)
    previous = None
    for number, run in enumerate(runs, start=1):
        if previous is not None and run["model"] != previous:
            lines.append(r"\midrule")
        previous = run["model"]
        lines.append(rf"\added{{{number}}} & {model_name(run['model'])} & {PROMPT_NAMES[run['configuration']]} & "
                     f"{MODALITY_NAMES[run['modality']]} & {number_cells(run)}" + r" \\")
    lines.append(r"\end{longtable}")
    write_table("appendix_exp1.tex", lines, len(runs))


def appendix_exp2(runs):
    """Rows in the order: encoding pair, model and input form, dataset, prompt constructor."""
    runs = sorted(runs, key=lambda run: (PAIRS.index(run["pair"]), ARMS.index(run["arm"]),
                                         MODALITIES.index(run["modality"]),
                                         CONFIGURATIONS.index(run["configuration"])))
    lines = start_of_table(["Model", "Input as", "Prompt", "Dataset"], "tab:appendix_exp2", CAPTION_EXP2)
    previous = None
    for number, run in enumerate(runs, start=1):
        if previous is not None and (run["pair"], run["arm"]) != previous:
            lines.append(r"\midrule")
        previous = (run["pair"], run["arm"])
        prompts = IMAGE_PROMPT_NAMES if run["arm"] == "vlm_image" else PROMPT_NAMES
        lines.append(rf"\added{{{number}}} & {model_name(run['model'])} & {ARM_NAMES[run['arm']]} & {prompts[run['configuration']]} & "
                     f"{MODALITY_NAMES[run['modality']]} & {number_cells(run)}" + r" \\")
    lines.append(r"\end{longtable}")
    write_table("appendix_exp2.tex", lines, len(runs))


def main():
    connection = sqlite3.connect(DATABASE)
    appendix_exp1(read_runs(connection, "experiment_1"))
    appendix_exp2(read_runs(connection, "experiment_3"))


if __name__ == "__main__":
    main()
