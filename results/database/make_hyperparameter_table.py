"""Write the supplementary table with the hyperparameters of fine-tuning and generation.

    conda activate atomgpt && python make_hyperparameter_table.py

Reads, for each of the 528 runs of EXP1 (results/experiment_1) and EXP2 (results/experiment_3):

    config.json                                  the settings that the run was given
    run/outputs/config.json                      the settings that AtomGPT wrote down when training last started
    run/outputs/early_stopping/state.json        the training step of every early-stopping check

Reads the sampling settings of EXP3 from the scripts that wrote its job files
(results/experiment_2/runs.py and results/experiment_2_images/make_job_files.py).

Writes paper/tables/appendix_hyperparameters.tex.

The table is not one row per run. Its first part gives the settings that all runs share, and its
second part gives the settings that depend on the model. The script stops with a message if a
setting that the table presents as shared is not the same in all runs. The 41 runs of EXP1 that
were started first have a few other settings. The table gives those values next to the shared
ones, and the script checks them too.
"""
import json
import math
import re
from collections import Counter

import database
from make_appendix_tables import MODEL_CLASSES, PAIRS, TABLES, model_name

RESULTS = database.REPO / "results"
MODELS_EXP1 = ["Qwen3-0.6B", "Qwen3-1.7B", "Qwen3-4B", "Qwen3-8B", "Qwen3-14B",
               "Gemma-3-270M", "Gemma-3-1B", "Gemma-3-4B", "Gemma-3-12B"]
MODELS_EXP2 = ["Qwen3-8B", "Qwen3-VL-8B", "Llama-3.1-8B", "Llama-3.2-11B-Vision", "Mistral-Nemo-12B", "Pixtral-12B"]

# Settings that must be the same in the config.json of all 528 runs.
SHARED = {"load_in_4bit": True, "lora_rank": 16, "lora_alpha": 16, "optim": "adamw_8bit", "lr_scheduler_type": "linear",
          "num_epochs": 50, "seed_val": 676767, "early_stopping": True, "early_stopping_strategy": "steps",
          "early_stopping_min_delta": 0.0, "early_stopping_min_valid_fraction": 0.5}
# Settings that only the text trainer has, and settings that only the vision trainer has.
SHARED_TEXT = {"max_seq_length": 2048}
SHARED_IMAGE = {"weight_decay": 0.0, "finetune_vision_layers": False, "finetune_language_layers": True,
                "finetune_attention_modules": True, "finetune_mlp_modules": True}
# Early stopping: (checks per epoch, validation records per check, patience).
EARLY_STOPPING = (2, 50, 4)
EARLY_STOPPING_FIRST_RUNS = (4, 200, 8)

# Values that are not in config.json. They come from the AtomGPT code (the submodule atomgpt and the
# checkouts atomgpt-experiment-2 and atomgpt-experiment-3).
LORA_DROPOUT = 0           # inverse_models.py main() and inverse_vision.py get_model(); bias="none" in both
LORA_SEED = 3407           # inverse_models.py main() and inverse_vision.py get_model(): random_state
LORA_MODULES = ["q_proj", "k_proj", "v_proj", "o_proj",
                "gate_proj", "up_proj", "down_proj"]  # inverse_models.py main(): desired_targets
WEIGHT_DECAY_TEXT = 0.01   # rl.py, "Edit GA / bsz and weight_decay": the default of the text trainer, which
                           # inverse_models.py main() does not change; also in run/lora_model/training_args.bin
MAX_GRAD_NORM = 1          # the default of transformers TrainingArguments; also in training_args.bin
ADAM = (0.9, 0.999, "10^{-8}")  # the defaults of transformers TrainingArguments; also in training_args.bin
TOKEN_MARGIN = 25          # inverse_models.py main() and inverse_vision.py train_from_alpaca(): max_new_tokens
TOKEN_LIMIT_FIRST_RUNS = 1024  # inverse_models.py before the AtomGPT commit 12ac4b8 of 2026-12-02
IMAGE_PIXELS = 256         # datasets/experiment_3/make_datasets.py: the size of every rendered image


def display_name(repo_id):
    """'unsloth/gemma-3-270m-it-unsloth-bnb-4bit' -> 'Gemma-3-270M', as in the manuscript."""
    name = model_name(repo_id).replace("Meta-", "").replace("gemma", "Gemma")
    for ending in ["-it", "-Instruct-2407", "-Instruct", "-2409"]:
        name = name.removesuffix(ending)
    name = name.replace("Mistral-Nemo", "Mistral-Nemo-12B")
    return re.sub(r"(\d)([bm])\b", lambda match: match[1] + match[2].upper(), name)


def read_runs():
    """Every run of EXP1 and EXP2 as a dictionary."""
    exp1 = [path for name in MODEL_CLASSES for path in (RESULTS / "experiment_1" / name).glob("*/*/*/config.json")]
    exp2 = [path for name in PAIRS for path in (RESULTS / "experiment_3" / name).glob("*/*/*/config.json")]
    runs = []
    for path in sorted(exp1) + sorted(exp2):
        config = json.loads(path.read_text())
        if "gemma-3-27b" in config["model_name"]:
            continue  # this model was dropped before its runs were made
        outputs = path.parent / "run" / "outputs"
        checks = json.loads((outputs / "early_stopping" / "state.json").read_text())["checks"]
        runs.append({"path": path, "config": config, "experiment": "EXP1" if path in exp1 else "EXP2",
                     "model": display_name(config["model_name"]), "image": "vlm_image" in path.parts,
                     "written_by_atomgpt": json.loads((outputs / "config.json").read_text()),
                     "check_steps": [check["step"] for check in checks]})
    return runs


def require(condition, run, message):
    if not condition:
        raise SystemExit(f"{run['path']}: {message}")


def check_shared(run, expected):
    for name, value in expected.items():
        for config in [run["config"], run["written_by_atomgpt"]]:
            require(config.get(name) == value, run,
                    f"{name} is {config.get(name)}, but the table says that it is {value} in all runs")


def steps_per_epoch(run):
    config = run["config"]
    return math.ceil(config["num_train"] / (config["per_device_train_batch_size"] * config["gradient_accumulation_steps"]))


def early_stopping_of(run):
    """'shared', 'first' (the settings of the runs that were started first) or 'both' (changed when the run continued)."""
    config = run["written_by_atomgpt"]
    found = (config["early_stopping_steps"], config["early_stopping_num_val"], config["early_stopping_patience"])
    checks, records, patience = EARLY_STOPPING
    shared = (round(steps_per_epoch(run) / checks), records, patience)
    checks, records, patience = EARLY_STOPPING_FIRST_RUNS
    first = (round(steps_per_epoch(run) / checks), records, patience)
    if abs(found[0] - first[0]) <= 1 and found[1:] == first[1:]:
        return "first"
    require(found == shared, run, f"the early-stopping settings {found} are neither {shared} nor {first}")
    # The last check is made when training ends, at any step. All others are at multiples of the interval.
    if all(step % found[0] == 0 for step in run["check_steps"][:-1]):
        return "shared"
    return "both"


def check_runs(runs):
    """Stop if the table would be wrong for a run. Returns how many runs have which early-stopping settings."""
    if len(runs) != 528:
        raise SystemExit(f"Found {len(runs)} runs, but EXP1 and EXP2 have 528.")
    kinds = Counter()
    for run in runs:
        config = run["config"]
        check_shared(run, SHARED)
        check_shared(run, SHARED_IMAGE if run["image"] else SHARED_TEXT)
        for name in ["learning_rate", "per_device_train_batch_size", "gradient_accumulation_steps", "warmup_steps"]:
            require(config[name] == run["written_by_atomgpt"][name], run, f"{name} differs between the two config.json files")

        # The runs that were started first are the ones with gradient accumulation.
        run["first"] = config["gradient_accumulation_steps"] == 4
        warmup = 50 if run["first"] else round(0.10 * steps_per_epoch(run))
        require(config["warmup_steps"] == warmup, run, f"warmup_steps is {config['warmup_steps']}, not {warmup}")
        kind = early_stopping_of(run)
        require(run["first"] or kind == "shared", run, "only the runs that were started first may have other early stopping")
        if run["first"]:
            kinds[(run["model"], kind)] += 1
    return kinds


def model_rows(runs, experiment):
    """One row per model and combination of batch size, learning rate and generation batch size."""
    counts = Counter()
    for run in runs:
        if run["experiment"] == experiment:
            config = run["config"]
            counts[(run["model"], config["per_device_train_batch_size"], config["gradient_accumulation_steps"],
                    config["learning_rate"], run["written_by_atomgpt"]["gen_batch_size"], run["first"])] += 1
    return counts


def scientific(number):
    """0.000141 -> '$1.41 \\times 10^{-4}$'."""
    digits, exponent = f"{number:.2e}".split("e")
    return rf"${digits.rstrip('0').rstrip('.')} \times 10^{{{int(exponent)}}}$"


def model_part(runs):
    lines = []
    counts = model_rows(runs, "EXP1")
    if {key[0] for key in counts} != set(MODELS_EXP1):
        raise SystemExit(f"The models of EXP1 are {sorted({key[0] for key in counts})}.")
    for model in MODELS_EXP1:
        # The runs that were started first come first.
        for key in sorted((key for key in counts if key[0] == model), key=lambda key: not key[5]):
            _, batch, accumulation, rate, generation, first = key
            mark = "$^{a}$" if first else ""
            lines.append(f"EXP1 & {model}{mark} & {counts[key]} & {batch} & {accumulation} & {scientific(rate)} & {generation} \\\\")

    counts = model_rows(runs, "EXP2")
    if {key[0] for key in counts} != set(MODELS_EXP2) or len({key[1:] for key in counts}) != 1:
        raise SystemExit(f"The six models of EXP2 do not have the same settings: {counts}")
    _, batch, accumulation, rate, generation, _ = next(iter(counts))
    lines.append(f"EXP2 & All six models & {sum(counts.values())} & {batch} & {accumulation} & {scientific(rate)} & {generation} \\\\")
    return lines


def sampling_settings(path):
    """The seed, the number of parsed outputs and the largest number of outputs in a script of EXP3."""
    text = path.read_text()
    return [int(re.search(rf"^{name} = (\d+)", text, re.MULTILINE)[1]) for name in ["SEED", "NUM_PARSED", "MAX_OUTPUTS"]]


def shared_part():
    image_seed, image_parsed, image_most = sampling_settings(RESULTS / "experiment_2_images" / "make_job_files.py")
    text_seed, text_parsed, text_most = sampling_settings(RESULTS / "experiment_2" / "runs.py")
    if not image_seed == text_seed == SHARED["seed_val"]:
        raise SystemExit("The seed of EXP3 is not the seed of fine-tuning.")
    modules = ", ".join(r"\texttt{" + name.replace("_", r"\_") + "}" for name in LORA_MODULES)
    seed = SHARED["seed_val"]
    return [
        ("Fine-tuning", None),
        ("Quantization of the pretrained model", "4-bit (bitsandbytes)"),
        ("LoRA", rf"rank $r={SHARED['lora_rank']}$, $\alpha={SHARED['lora_alpha']}$, dropout {LORA_DROPOUT}, no bias"),
        ("LoRA target modules", modules + " of the language model"),
        ("Optimizer", rf"8-bit AdamW, $\beta_1={ADAM[0]}$, $\beta_2={ADAM[1]}$, $\epsilon={ADAM[2]}$"),
        ("Weight decay", f"{WEIGHT_DECAY_TEXT} (0 when the experimental input is an image)"),
        ("Largest gradient norm", f"{MAX_GRAD_NORM}"),
        ("Learning-rate schedule", "linear warmup, then linear decay to 0 at the last of the 50 epochs"),
        ("Warmup", r"10\% of the steps of one epoch (50 steps$^{a}$)"),
        ("Largest number of epochs", f"{SHARED['num_epochs']}"),
        ("Largest sequence length", "2{,}048 tokens (no limit if the experimental input is an image)"),
        ("Numerical precision", "bfloat16"),
        ("Seed", f"{seed} (LoRA initialization: {LORA_SEED})"),
        ("Size of the rendered images", rf"${IMAGE_PIXELS} \times {IMAGE_PIXELS}$ pixels"),
        ("Early stopping", None),
        ("Metric", "ccRMSD of structures generated for 50 (200$^{b}$) validation structures"),
        ("Interval between checks", "half an epoch (a quarter of an epoch$^{b}$)"),
        ("Patience", "4 (8$^{b}$) checks without a lower ccRMSD"),
        ("Condition for a check to count", r"at least 50\% of the generated structures can be parsed"),
        ("Model kept for the test set", "the model of the check with the lowest ccRMSD"),
        ("Generation for the test set (EXP1 and EXP2)", None),
        ("Decoding", "greedy, one output per test structure"),
        ("Largest number of new tokens", f"longest target text of the dataset plus {TOKEN_MARGIN} tokens (1{{,}}024 tokens$^{{a}}$)"),
        ("Sampling (EXP3)", None),
        ("Decoding", r"temperature 1, no top-$k$ or top-$p$ truncation"),
        ("Outputs, Qwen3-VL-8B", f"until {image_parsed} can be parsed, at most {image_most} per structure"),
        ("Outputs, Qwen3-4B and Gemma-3-4B", f"until {text_parsed} can be parsed, at most {text_most} per structure"),
    ]


CAPTION = (r"\textbf{Hyperparameters of fine-tuning and generation.} The upper part gives the settings that the 528 population "
           r"evaluations of EXP1 and EXP2 share, and the sampling settings of the distributional evaluation (EXP3), which uses "
           r"models that were fine-tuned in EXP1 and EXP2. The lower part gives the settings that depend on the model. Batch "
           r"is the number of structures per forward pass, Accum. is the number of gradient accumulation steps, and Gen. batch is "
           r"the number of test structures generated together. The effective batch size is the product of Batch and Accum. "
           r"$^{a}$ marks the %d population evaluations of Qwen3-0.6B and Qwen3-1.7B that were started first and the values that "
           r"they use. $^{b}$ marks the values that %d of these %d used throughout. The other %d started with these "
           r"values and continued with the shared values after an interruption. The values of each population "
           r"evaluation are recorded in the file \texttt{run/outputs/config.json} of its run directory in \texttt{results/}.")


def main():
    runs = read_runs()
    kinds = check_runs(runs)
    print("Early-stopping settings of the runs that were started first:", dict(kinds))
    first = sum(kinds.values())
    unchanged = sum(count for (_, kind), count in kinds.items() if kind == "first")
    changed = sum(count for (_, kind), count in kinds.items() if kind == "both")
    if unchanged + changed != first:
        raise SystemExit("The caption does not describe all of the runs that were started first.")

    lines = [r"\begin{table}[htbp]", r"\centering",
             r"\caption{\added{" + CAPTION % (first, unchanged, first, changed) + "}}",
             r"\label{tab:appendix_hyperparameters}", r"{\small\color{red}",
             r"\begin{tabular}{@{}l@{\hspace{1em}}p{0.55\textwidth}@{}}", r"\toprule", r"Hyperparameter & Value \\"]
    for name, value in shared_part():
        if value is None:
            lines += [r"\midrule", rf"\multicolumn{{2}}{{@{{}}l}}{{\textbf{{{name}}}}} \\"]
        else:
            lines.append(rf"\hspace{{1em}}{name} & \raggedright {value} \tabularnewline")
    lines += [r"\bottomrule", r"\end{tabular}", "", r"\vspace{1.2em}", "",
              r"\begin{tabular}{llrrrrr}", r"\toprule",
              r"Experiment & Model & Runs & Batch & Accum. & Learning rate & Gen. batch \\", r"\midrule"]
    lines += model_part(runs)
    lines += [r"\bottomrule", r"\end{tabular}}", r"\end{table}"]
    path = TABLES / "appendix_hyperparameters.tex"
    path.write_text("\n".join(lines) + "\n")
    print("Wrote", path)


if __name__ == "__main__":
    main()
