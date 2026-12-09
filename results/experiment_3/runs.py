"""The runs of Experiment 3 (vision versus text): which model, arm, modality and configuration.

Each run has its own directory:  results/experiment_3/<pair>/<arm>/<modality>/<configuration>/

    pairs           qwen, llama, mistral: a text model and the vision model built on it
    arms            llm_text   the text model, the signal written as text
                    vlm_text   the vision model, the signal written as text
                    vlm_image  the vision model, the signal shown as an image
    modalities      xrd, stem, ir, raman, ins, uvvis, edos, nqr
    configurations  formula, formula_spg, formula_signal, formula_signal_spg

vlm_image has only formula_signal and formula_signal_spg. Without a signal there is no
image, so its formula and formula_spg runs would be the vlm_text runs again: same model,
same text, same trainer. score_experiment_3.py fills those two rows from the vlm_text runs.
That makes 3 pairs x (4 + 4 + 2) configurations x 8 modalities = 240 runs.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATASETS = REPO / "datasets" / "experiment_3"

PAIRS = {
    "qwen": {
        "llm": "unsloth/Qwen3-8B-unsloth-bnb-4bit",
        "vlm": "unsloth/Qwen3-VL-8B-Instruct-unsloth-bnb-4bit",
    },
    "llama": {
        "llm": "unsloth/Meta-Llama-3.1-8B-Instruct-bnb-4bit",
        "vlm": "unsloth/Llama-3.2-11B-Vision-Instruct-unsloth-bnb-4bit",
    },
    "mistral": {
        "llm": "unsloth/Mistral-Nemo-Instruct-2407-bnb-4bit",
        "vlm": "unsloth/Pixtral-12B-2409-bnb-4bit",
    },
}

# arm: (which model of the pair, how the signal is given)
ARMS = {
    "llm_text": ("llm", "text"),
    "vlm_text": ("vlm", "text"),
    "vlm_image": ("vlm", "image"),
}

MODALITIES = ["xrd", "stem", "ir", "raman", "ins", "uvvis", "edos", "nqr"]
CONFIGURATIONS = ["formula", "formula_spg", "formula_signal", "formula_signal_spg"]
IMAGE_CONFIGURATIONS = ["formula_signal", "formula_signal_spg"]


def all_runs():
    """Every run, as a dict: pair, arm, modality, configuration, model, representation, dataset, leaf."""
    runs = []
    for pair, models in PAIRS.items():
        for arm, (which_model, representation) in ARMS.items():
            for modality in MODALITIES:
                for configuration in CONFIGURATIONS:
                    if representation == "image" and configuration not in IMAGE_CONFIGURATIONS:
                        continue  # the same run as vlm_text (see above)
                    runs.append({
                        "pair": pair,
                        "arm": arm,
                        "modality": modality,
                        "configuration": configuration,
                        "model": models[which_model],
                        "representation": representation,
                        "dataset": DATASETS / modality / representation / configuration,
                        "leaf": HERE / pair / arm / modality / configuration,
                    })
    return runs
