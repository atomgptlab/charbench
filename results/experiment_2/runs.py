"""The runs of Experiment 2 (stochastic error histograms).

One run = one combination of model, information configuration and modality.
A run takes the model that Experiment 1 trained for that combination and
samples many crystal structures for each of 10 test materials.

    2 models x 4 information configurations x 7 modalities = 56 runs

Each run has its own directory:
    results/experiment_2/<model_class>/<model_name>/<configuration>/<modality>/

The reduced set (5 runs, 3 materials each) is a quick check that the whole
chain works before the 56 runs are submitted. It is written under
    results/experiment_2/reduced_set/<the same four directory levels>/
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
EXPERIMENT_1 = REPO / "results" / "experiment_1"
ATOMGPT = Path("/data/ccamp104/repositories/atomgpt-experiment-2")

MODELS = [
    # (model_class, model_name)
    ("qwen3", "Qwen3-4B-unsloth-bnb-4bit"),
    ("gemma-3", "gemma-3-4b-it-unsloth-bnb-4bit"),
]
CONFIGURATIONS = ["formula", "formula_spg", "formula_signal", "formula_signal_spg"]
MODALITIES = ["ir", "raman", "ins", "uvvis", "nqr", "xrd", "edos"]

SEED = 676767
MATERIALS_PER_MODALITY = 10
NUM_PARSED = 30     # sample until this many texts parse as a crystal ...
MAX_OUTPUTS = 60    # ... but never more than this many texts per material

# The reduced set. For both models: the shortest prompts (formula) and the
# longest prompts (xrd with formula, signal and space group). For Qwen3 also
# the smallest dataset (ir), so three different modalities are covered.
REDUCED_SET = [
    # (model_name, configuration, modality)
    ("Qwen3-4B-unsloth-bnb-4bit", "formula", "edos"),
    ("Qwen3-4B-unsloth-bnb-4bit", "formula_signal_spg", "xrd"),
    ("Qwen3-4B-unsloth-bnb-4bit", "formula_signal", "ir"),
    ("gemma-3-4b-it-unsloth-bnb-4bit", "formula", "edos"),
    ("gemma-3-4b-it-unsloth-bnb-4bit", "formula_signal_spg", "xrd"),
]
REDUCED_SET_MATERIALS = 3


def all_runs(reduced_set=False):
    """Every run as a dict. With reduced_set=True, only the runs of the reduced set."""
    runs = []
    for model_class, model_name in MODELS:
        for configuration in CONFIGURATIONS:
            for modality in MODALITIES:
                if reduced_set and (model_name, configuration, modality) not in REDUCED_SET:
                    continue
                leaf = Path(model_class) / model_name / configuration / modality
                training_dir = EXPERIMENT_1 / leaf
                top = HERE / "reduced_set" if reduced_set else HERE
                prefix = "cb2reduced" if reduced_set else "cb2"
                runs.append({
                    "model_class": model_class,
                    "model_name": model_name,
                    "configuration": configuration,
                    "modality": modality,
                    # the finished Experiment 1 training run
                    "training_dir": training_dir,
                    "training_config": training_dir / "config.json",
                    "trained_weights": training_dir / "run" / "lora_model" / "adapter_model.safetensors",
                    "training_job_name": f"cb_{modality}_{configuration}_{model_name}",
                    # this run
                    "dir": top / leaf,
                    "job_name": f"{prefix}_{modality}_{configuration}_{model_name}",
                })
    return runs
