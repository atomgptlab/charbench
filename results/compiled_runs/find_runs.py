"""List every run that has test-set predictions, from both data sources of the paper.

Source "charbench": this repository, results/figure_3_*/<class>/<model>/<dataset>/.
Source "kamal":     the directory named in kamals_source_paths.txt.

Writes manifest.json next to this script. It holds one record per run saying
where the predictions are and what the run was (modality, model, what the
prompt contained, ...), plus a list of runs that were trained but have no
predictions yet. Nothing is scored here; score_runs.py does that.

Needs only the standard library:  python find_runs.py
"""
import glob
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
KAMAL = open(f"{REPO}/kamals_source_paths.txt").read().split()[0].rstrip("/")

# What the prompt gives the model besides the instruction.
FORMULA = "formula"
SIGNAL = "formula+signal"
SPG_SIGNAL = "formula+spacegroup+signal"

# Kamal names runs with short model tags: tag -> (Hugging Face id, base name in our model registry).
KAMAL_MODELS = {
    "qwen3_4b": ("unsloth/Qwen3-4B-Base", "Qwen3-4B"),
    "mistral7b": ("unsloth/mistral-7b", None),
    "glm4_9b": ("unsloth/GLM-4-9B-0414", None),
    "gptoss20b": ("openai/gpt-oss-20b", "gpt-oss-20b"),
    "qwen3vl_8b": ("unsloth/Qwen3-VL-8B-Instruct", "Qwen3-VL-8B-Instruct"),
}
# Kamal's probe names -> the paper's modality names.
KAMAL_PROBES = {"ir": "ir", "raman": "raman", "ins": "ins", "uvvis": "uvvis",
                "nqr": "nqr", "edos": "edos", "diffract": "xrd", "microscopy": "stem"}
# Some of Kamal's log files use a shorter model tag.
KAMAL_LOG_TAGS = {"glm4_9b": "glm", "gptoss20b": "gptoss"}


def new_run(run_id, **fields):
    """One manifest record. Every record has the same keys; unknown ones stay None."""
    run = {
        "run_id": run_id,
        "source": None,              # "charbench" or "kamal"
        "group": None,               # which set of runs inside the source
        "modality": None,            # ir, raman, ins, uvvis, nqr, xrd, stem, edos
        "model": None,               # Hugging Face id of the base model
        "n_parameters": None,        # of the base model, from full_model_registry.json
        "quantization": None,        # how the base model was loaded for training
        "representation": "text",    # "text" (peak list) or "image" (rendered pattern)
        "train_conditioning": None,  # FORMULA, SIGNAL or SPG_SIGNAL
        "test_conditioning": None,   # differs from train only in Kamal's cross_eval runs
        "dataset": None,
        "n_test": None,              # size of the test set, when the run records it
        "predictions_file": None,
        "predictions_format": None,  # "poscar_csv" or "crystal_json", see score_runs.py
        "targets_file": None,        # only when the predictions file has no targets
        "run_dir": None,             # where the run was trained, when it is on this cluster
        "train_seconds": None,
        "eval_seconds": None,
        "reported_metrics": None,    # the run's own metrics.json, copied as it is
        "notes": None,
    }
    run.update(fields)
    return run


def load_parameter_counts():
    """Parameter count by Hugging Face repo id and by base model name."""
    counts = {}

    def walk(node):
        if isinstance(node, dict):
            if "repo_id" in node and "parameters" in node:
                counts[node["repo_id"]] = node["parameters"]["count"]
                counts[node["base_name"]] = node["parameters"]["count"]
            for value in node.values():
                walk(value)

    walk(json.load(open(f"{REPO}/results/full_model_registry.json")))
    return counts


def seconds_in_logs(log_globs, label):
    """The last number that follows `label` in the log files matching log_globs."""
    found = None
    for log_glob in log_globs:
        for path in sorted(glob.glob(log_glob)):
            text = open(path, errors="ignore").read()
            for number in re.findall(re.escape(label) + r"\s*([0-9]+\.?[0-9]*)", text):
                found = float(number)
    return found


def read_json_if_there(path):
    return json.load(open(path)) if os.path.exists(path) else None


def charbench_runs(counts):
    """Runs trained in this repository for Figure 3 (AtomGPT, 4-bit base models)."""
    # dataset name -> (modality, representation), from the dataset map
    dataset_map = json.load(open(f"{REPO}/datasets/hugging_face_source/map.json"))
    kind_of = {}
    for modality, kinds in dataset_map.items():
        kind_of[kinds["textual"]["name"]] = (modality, "text")
        kind_of[kinds["visual"]["name"]] = (modality, "image")

    runs, missing = [], []
    for config_path in sorted(glob.glob(f"{REPO}/results/figure_3_*/*/*/*/config.json")):
        run_dir = os.path.dirname(config_path)
        config = json.load(open(config_path))
        dataset = os.path.basename(run_dir)
        model_name = os.path.basename(os.path.dirname(run_dir))
        modality, representation = kind_of[dataset]
        run_id = f"charbench/{model_name}/{dataset}"

        csv_files = glob.glob(f"{run_dir}/AI-AtomGen-*-test-rmse.csv")
        if not csv_files:
            missing.append({"run_id": run_id, "run_dir": run_dir,
                            "why": "no test-prediction CSV in the run directory"})
            continue
        eval_seconds = seconds_in_logs([f"{run_dir}/run/*.out"], "\nEval time taken:")
        notes = None
        if eval_seconds is None:
            notes = "The job ended before evaluation finished (its log has no 'Eval time taken'), so the CSV holds only part of the test set."
        runs.append(new_run(
            run_id,
            source="charbench",
            group="figure_3",
            modality=modality,
            model=config["model_name"],
            n_parameters=counts.get(config["model_name"]),
            quantization="bnb-4bit" if config["load_in_4bit"] else "none",
            representation=representation,
            # every dataset in the map is the no-space-group version ("nosg": true)
            train_conditioning=SIGNAL,
            test_conditioning=SIGNAL,
            dataset=dataset,
            n_test=config["num_test"],
            predictions_file=csv_files[0],
            predictions_format="poscar_csv",
            run_dir=run_dir,
            train_seconds=seconds_in_logs([f"{run_dir}/run/*.out"], "\nTime taken:"),
            eval_seconds=eval_seconds,
            notes=notes,
        ))
    return runs, missing


def kamal_train_seconds(logs_dir, probe, tag):
    short_tag = KAMAL_LOG_TAGS.get(tag, tag)
    log_globs = [f"{logs_dir}/*tr_{probe}_{tag}_*.out", f"{logs_dir}/{probe}_{short_tag}_tr_*.out"]
    return seconds_in_logs(log_globs, "'train_runtime':")


def kamal_leaderboard_runs(counts):
    """The runs behind the old manuscript's results table, kept as JARVIS-Leaderboard files."""
    text_root = f"{KAMAL}/text_only/with_spg"
    vlm_root = f"{KAMAL}/vlm/without_spg"
    runs = []
    for folder in sorted(glob.glob(f"{text_root}/repro/leaderboard_contributions/*")):
        name = os.path.basename(folder)                  # e.g. irgpt_qwen3_4b
        probe, tag = name.split("gpt_")
        model, base_name = KAMAL_MODELS[tag]
        is_image = tag == "qwen3vl_8b"

        if is_image:
            run_dir = f"{vlm_root}/model_{probe}_{tag}_real"
            train_seconds = seconds_in_logs([f"{vlm_root}/logs/vlm_{probe}_real_*.out"], "'train_runtime':")
        else:
            run_dir = f"{text_root}/runs/{probe}_{tag}"
            train_seconds = kamal_train_seconds(f"{text_root}/logs", probe, tag)

        notes = None
        if probe in ("diffract", "microscopy"):
            # these were trained outside the spectragpt directory, which we cannot read
            conditioning, dataset = None, None
            notes = "Trained outside the spectragpt directory; whether the prompt held the space group is not recorded here."
        elif is_image:
            conditioning, dataset = SIGNAL, f"spectragpt-vlm-{probe}"   # the image runs never had the space group
        else:
            conditioning, dataset = SPG_SIGNAL, f"{probe}gpt_dft"

        runs.append(new_run(
            f"kamal/with_spg_table/{name}",
            source="kamal",
            group="with_spg_table",
            modality=KAMAL_PROBES[probe],
            model=model,
            n_parameters=counts.get(base_name),
            quantization="none (bf16)",
            representation="image" if is_image else "text",
            train_conditioning=conditioning,
            test_conditioning=conditioning,
            dataset=dataset,
            predictions_file=glob.glob(f"{folder}/AI-AtomGen-*-test-rmse.csv.zip")[0],
            predictions_format="poscar_csv",
            run_dir=run_dir if os.path.isdir(run_dir) else None,
            train_seconds=train_seconds,
            reported_metrics=read_json_if_there(f"{run_dir}/metrics.json"),
            notes=notes,
        ))
    return runs


def kamal_qwen3_4b_ablation_runs(counts):
    """Kamal's Qwen3-4B runs that change what the prompt contains."""
    text_root = f"{KAMAL}/text_only"
    # (folder, middle of the run name, folder of the test set, train prompt, test prompt)
    groups = [
        ("without_spg", "_nosg_", "without_spg/data/{probe}_nosg", SIGNAL, SIGNAL),
        ("formula_only", "_fonly_", "formula_only/data/{probe}_fonly", FORMULA, FORMULA),
        ("cross_eval", "_trainspg_testnosg_", "without_spg/data/{probe}_nosg", SPG_SIGNAL, SIGNAL),
    ]
    runs, missing = [], []
    for group, middle, data_folder, train_conditioning, test_conditioning in groups:
        for run_dir in sorted(glob.glob(f"{text_root}/{group}/runs/*")):
            if not os.path.exists(f"{run_dir}/gen_greedy.json"):
                continue
            if not os.access(f"{run_dir}/gen_greedy.json", os.R_OK):
                missing.append({"run_id": f"kamal/{group}/{os.path.basename(run_dir)}", "run_dir": run_dir,
                                "why": "gen_greedy.json exists but only its owner can read it"})
                continue
            probe, tag = os.path.basename(run_dir).split(middle)
            model, base_name = KAMAL_MODELS[tag]
            data_folder_here = data_folder.format(probe=probe)
            runs.append(new_run(
                f"kamal/{group}/{os.path.basename(run_dir)}",
                source="kamal",
                group=group,
                modality=KAMAL_PROBES[probe],
                model=model,
                n_parameters=counts.get(base_name),
                quantization="none (bf16)",
                train_conditioning=train_conditioning,
                test_conditioning=test_conditioning,
                dataset=os.path.basename(data_folder_here),
                predictions_file=f"{run_dir}/gen_greedy.json",
                predictions_format="crystal_json",
                targets_file=f"{text_root}/{data_folder_here}/test.json",
                run_dir=run_dir,
                train_seconds=kamal_train_seconds(f"{text_root}/{group}/logs", probe, tag),
                reported_metrics=read_json_if_there(f"{run_dir}/metrics.json"),
            ))
    return runs, missing


def kamal_gptoss_runs(counts):
    """gpt-oss-20B runs (space group in the prompt). Each was evaluated twice."""
    text_root = f"{KAMAL}/text_only/with_spg"
    model, base_name = KAMAL_MODELS["gptoss20b"]
    runs = []
    for path in sorted(glob.glob(f"{text_root}/runs/*_gptoss20b/gen_greedy*.json")):
        run_dir = os.path.dirname(path)
        probe = os.path.basename(run_dir).split("_")[0]
        variant = os.path.basename(path)[:-len(".json")]     # gen_greedy or gen_greedy_16bit
        runs.append(new_run(
            f"kamal/with_spg_gptoss/{probe}gpt_gptoss20b/{variant}",
            source="kamal",
            group="with_spg_gptoss",
            modality=KAMAL_PROBES[probe],
            model=model,
            n_parameters=counts.get(base_name),
            quantization="none (bf16)",
            train_conditioning=SPG_SIGNAL,
            test_conditioning=SPG_SIGNAL,
            dataset=f"{probe}gpt_dft",
            predictions_file=path,
            predictions_format="crystal_json",
            run_dir=run_dir,
            train_seconds=kamal_train_seconds(f"{text_root}/logs", probe, "gptoss20b"),
            notes="Two evaluations of one adapter: gen_greedy.json and gen_greedy_16bit.json (base model loaded in 16-bit).",
        ))
    return runs


def kamal_extra_image_runs(counts, already_listed):
    """Image runs with predictions that are not among the leaderboard files (eDOS)."""
    vlm_root = f"{KAMAL}/vlm/without_spg"
    runs = []
    for path in sorted(glob.glob(f"{vlm_root}/model_*_real/gen_greedy.json")):
        run_dir = os.path.dirname(path)
        probe, tag = re.match(r"model_([a-z]+)_(.+)_real", os.path.basename(run_dir)).groups()
        if f"kamal/with_spg_table/{probe}gpt_{tag}" in already_listed:
            continue
        model, base_name = KAMAL_MODELS[tag]
        runs.append(new_run(
            f"kamal/vlm/{probe}gpt_{tag}",
            source="kamal",
            group="vlm",
            modality=KAMAL_PROBES[probe],
            model=model,
            n_parameters=counts.get(base_name),
            quantization="none (bf16)",
            representation="image",
            train_conditioning=SIGNAL,
            test_conditioning=SIGNAL,
            dataset=f"spectragpt-vlm-{probe}",
            predictions_file=path,
            predictions_format="crystal_json",
            run_dir=run_dir,
            train_seconds=seconds_in_logs([f"{vlm_root}/logs/vlm_{probe}_real_*.out"], "'train_runtime':"),
        ))
    return runs


def kamal_runs_without_predictions(already_listed):
    """Kamal's trained adapters that have no generations and no leaderboard files."""
    missing = []
    for run_dir in sorted(glob.glob(f"{KAMAL}/text_only/with_spg/runs/*")):
        probe, _, tag = os.path.basename(run_dir).partition("_")
        has_adapter = os.path.isdir(f"{run_dir}/final") or glob.glob(f"{run_dir}/checkpoint-*")
        has_predictions = glob.glob(f"{run_dir}/gen_greedy*.json") or glob.glob(f"{run_dir}/eval_test.json")
        in_table = f"kamal/with_spg_table/{probe}gpt_{tag}" in already_listed
        if has_adapter and not has_predictions and not in_table:
            missing.append({"run_id": f"kamal/with_spg/{os.path.basename(run_dir)}", "run_dir": run_dir,
                            "why": "adapter or checkpoints only, no generations"})
    for run_dir in sorted(glob.glob(f"{KAMAL}/vlm/without_spg/model_*")):
        if os.path.isdir(f"{run_dir}/final") and not os.path.exists(f"{run_dir}/gen_greedy.json"):
            missing.append({"run_id": f"kamal/vlm/{os.path.basename(run_dir)}", "run_dir": run_dir,
                            "why": "adapter only, no generations"})
    return missing


def main():
    counts = load_parameter_counts()
    runs, missing = charbench_runs(counts)
    runs += kamal_leaderboard_runs(counts)
    ablation_runs, ablation_missing = kamal_qwen3_4b_ablation_runs(counts)
    runs += ablation_runs
    missing += ablation_missing
    runs += kamal_gptoss_runs(counts)
    runs += kamal_extra_image_runs(counts, {run["run_id"] for run in runs})
    missing += kamal_runs_without_predictions({run["run_id"] for run in runs})

    manifest = {
        "sources": {"charbench": REPO, "kamal": KAMAL},
        "runs": runs,
        "runs_without_predictions": missing,
    }
    json.dump(manifest, open(f"{HERE}/manifest.json", "w"), indent=1)
    print(f"{len(runs)} runs with predictions, {len(missing)} without -> {HERE}/manifest.json")


if __name__ == "__main__":
    main()
