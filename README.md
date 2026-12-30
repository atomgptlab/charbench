# CharacterizationBench

CharacterizationBench is a benchmark of large language models (LLMs) and vision language models (VLMs) for
**crystal-structure prediction (CSP) from simulated characterization data**. Given a chemical formula and,
optionally, the space group and a spectrum, diffraction pattern or STEM image, a fine-tuned model generates the
full crystal structure: lattice lengths, angles, atom types and fractional coordinates.

This repository holds the code that builds the datasets, fine-tunes and evaluates the models, and makes the
figures and tables of the paper. It also holds the tabulated results behind those figures and tables.

- **Paper:** *Language models infer atomic structures from multimodal characterization data*,
  C. R. Campbell, A. Ajith, A. Waje, J. Lee, K. Choudhary (2026).
- **Datasets:** [knc6/characterizationbench](https://huggingface.co/datasets/knc6/characterizationbench) on Hugging Face
- **Leaderboard:** [JARVIS-Leaderboard, AtomGen](https://atomgptlab.github.io/jarvis_leaderboard/AI/AtomGen/)
- **Fine-tuned models:** [atomgptlab/charbench_checkpoints](https://huggingface.co/atomgptlab/charbench_checkpoints) on Hugging Face
- **Fine-tuning:** [AtomGPT](https://github.com/atomgptlab/atomgpt) · **Scoring:** [AtomBench](https://github.com/atomgptlab/atombench)

## The benchmark

Eight modalities, each a dataset that pairs crystal structures with simulated characterization data:

| Modality | Train | Val | Test |
|---|---:|---:|---:|
| Nuclear quadrupole resonance (NQR) | 8,769 | 1,096 | 1,097 |
| Infrared spectroscopy (IR) | 3,844 | 480 | 481 |
| Raman spectroscopy | 4,059 | 507 | 508 |
| Inelastic neutron scattering (INS) | 11,395 | 1,424 | 1,425 |
| UV–Vis absorption | 5,644 | 705 | 707 |
| Electronic density of states (eDOS) | 12,800 | 1,600 | 1,600 |
| X-ray diffraction (XRD) | 12,800 | 1,600 | 1,600 |
| Scanning transmission electron microscopy (STEM) | 2,805 | 350 | 352 |

Each modality is run with four prompts: `formula`, `formula_spg` (+ space group), `formula_signal` (+ the signal)
and `formula_signal_spg` (both).

| Experiment in the paper | Question | Runs | Code |
|---|---|---:|---|
| One | Effect of the space group, of each modality, and of model size (Qwen3 0.6B–14B, Gemma-3 270M–12B) | 288 | `results/experiment_1/` |
| Two | Signal as text versus as an image (Qwen3 / Qwen3-VL, Llama-3.1 / Llama-3.2-Vision, Mistral-Nemo / Pixtral) | 240 | `results/experiment_3/` |
| Three | Distributions of sampled structures | — | `results/experiment_2/`, `results/experiment_2_images/` |

> The folder names follow the order in which the experiments were run, not the numbering of the paper:
> `results/experiment_3/` is experiment **two** of the paper and `results/experiment_2/` is experiment **three**.

All runs: LoRA (r = 16, α = 16) on 4-bit base models, AdamW 8-bit, up to 50 epochs, early stopping on the ccRMSD of
50 validation records (checked every half epoch, patience 4), and greedy decoding on the test set. The 528
fine-tuning runs took 2,674 GPU hours on NVIDIA GB10 GPUs.

## Installation

```bash
git clone https://github.com/atomgptlab/charbench
cd charbench
conda create -n charbench python=3.10 -y
conda activate charbench
pip install -e .              # installs AtomGPT and AtomBench at the commits used in the paper
pip install -e ".[render]"    # optional: OVITO, for the crystal drawings in the figures
```

AtomGPT and AtomBench are installed from `pyproject.toml` and pinned to the commits that produced the paper.
AtomGPT commit `4d7407f` contains commit `d445bc7`, which ran experiment one, together with the vision and
sampling code of experiments two and three.

## Quick start: train a model and write leaderboard files

`scripts/train_and_predict.py` runs one benchmark end to end from Hugging Face. It downloads a dataset
configuration from [knc6/characterizationbench](https://huggingface.co/datasets/knc6/characterizationbench),
fine-tunes a base model from Hugging Face with AtomGPT using the settings of the paper, generates a structure for
every test material, and writes the seven files of the corresponding
[JARVIS-Leaderboard](https://github.com/atomgptlab/jarvis_leaderboard) AtomGen benchmark
(`AI-AtomGen-<probe>-<dataset>-test-rmse.csv.zip` and the six lattice-parameter `...-test-mae.csv.zip` files).

```bash
# Qwen3-4B on XRD with formula, space group and pattern (experiment one, dft_3d_small_diffract)
python scripts/train_and_predict.py --config xrd-formula_signal_spg \
    --model unsloth/Qwen3-4B-unsloth-bnb-4bit --out runs/qwen3_4b_xrd

# the full JARVIS-DFT XRD benchmark (dft_3d_diffract: 73,374 train / 8,152 test)
python scripts/train_and_predict.py --config dft_3d_diffract \
    --model unsloth/Qwen3-4B-unsloth-bnb-4bit --out runs/qwen3_4b_xrd_full

# only convert an existing predictions.csv into leaderboard files
python scripts/train_and_predict.py --config dft_3d_diffract --out runs/qwen3_4b_xrd_full --leaderboard-only
```

It needs one GPU. Any text configuration works (`<modality>-<prompt>`, `exp2-<modality>-text-<prompt>`,
`dft_3d_diffract`, `dft_3d_edos`), with any base model that AtomGPT supports, for example the Qwen3 and Gemma-3
models of the paper (`unsloth/gemma-3-12b-it-unsloth-bnb-4bit`, ...). Copy the seven zip files and a
`metadata.json` into `jarvis_leaderboard/contributions/<your_method>/` to submit them.

## Data

The datasets for every experiment are on Hugging Face:

```python
from datasets import load_dataset

# Experiment one: <modality>-<prompt>
ds = load_dataset("knc6/characterizationbench", "xrd-formula_signal_spg")

# Experiment two: exp2-<modality>-<text|image>-<prompt>
ds = load_dataset("knc6/characterizationbench", "exp2-stem-image-formula_signal")
```

Each record has an `id` (the JARVIS identifier), the `instruction` and `input` of the prompt, and the target
structure as text in `output`. The image configurations also have an `image` column. Except for STEM, the splits
of experiment one match the JARVIS-Leaderboard benchmarks `dft_3d_nqr`, `dft_3d_ir`, `ramandb_raman`,
`dft_3d_ins`, `dft_3d_uvvis`, `dft_3d_small_edos` and `dft_3d_small_diffract`.

To rebuild the datasets from the source data instead, see `datasets/` (`hugging_face_source/download.py`,
`experiment_1/make_alpaca_datasets.py` and `experiment_3/make_datasets.py`).

## Repository layout

```
datasets/
  hugging_face_source/       download of the source datasets (map.json lists them)
  experiment_1/              prompts of experiment one
  experiment_3/              text and image prompts of experiment two
  crystal_pattern_pairs/     simulated patterns used by the figures
results/
  experiment_1/              job files, GPU benchmark and submission of experiment one
  experiment_3/              job files, submission and scoring of experiment two
  experiment_2/              sampling and scoring of experiment three
  experiment_2_images/       sampling with and without the image (XRD and STEM)
  compiled_runs/             finds every finished run and scores its predictions
  database/                  scores of all runs, statistics and the tables of the paper
  compute_cost/              GPU hours per run and per model
  figure_*/                  scripts and tabulated data of each figure
  full_model_registry.json   every fine-tuned model with its run settings
scripts/train_and_predict.py dataset download, fine-tuning and leaderboard files in one command
pyproject.toml               dependencies
versions_of_the_paper.txt    package versions of the environments that produced the paper
```

## Reproducing the paper

1. **Fine-tune.** Each `results/experiment_*` folder has a `make_*` script that writes one run directory
   (`config.json` and a Slurm `train.sbatch`) per model, modality and prompt, and a `submit_*` script that queues
   the runs. A run fine-tunes with `atomgpt_inverse_train --config_name config.json` and writes its test
   predictions.
2. **Score.** `results/compiled_runs/score_runs.py` and `results/database/score_with_atombench.py` score the
   predictions with AtomBench (match rate, ccRMSD, lattice errors). `results/database/port_scores.py` collects
   them into an SQLite database.
3. **Figures and tables.** `results/figure_*/make_figure_*.py` and `results/database/make_*_tables.py` write the
   figures and LaTeX tables. The tabulated inputs of the figures (`*.json`, `*.csv`) are committed, so the figures
   can be redrawn without retraining.

### Remaking the tables without retraining

The table scripts read the database of scores (`results/database/results.sqlite`) and a few small files of each
run directory (its settings and its early-stopping record). These files are too large or too many for git, so
they are attached to the release as one archive, `charbench_run_records.tar.gz`. Unpack it at the root of the
repository and make the folders that the scripts write into:

```bash
curl -L -O https://github.com/atomgptlab/charbench/releases/download/v12.30.2026/charbench_run_records.tar.gz
tar xzf charbench_run_records.tar.gz
mkdir -p paper/paper/tables paper/paper/figures

cd results/database
python manuscript_numbers.py          # every number that the text of the paper quotes
python make_hypothesis_tables.py      # the summary table by question
python make_dataset_tables.py         # the best run of each dataset, and the sizes of the splits
python make_appendix_tables.py        # every metric of every run
python make_hyperparameter_table.py   # the settings of every run
```

The tables are written into `paper/paper/tables/` and the copies of the figures into `paper/paper/figures/`.

### Fine-tuned models

The 528 fine-tuned models (LoRA adapters) are at
[atomgptlab/charbench_checkpoints](https://huggingface.co/atomgptlab/charbench_checkpoints) on Hugging Face, one
folder per run.

### Versions

`pyproject.toml` pins AtomGPT and AtomBench to the commits that produced the paper.
`versions_of_the_paper.txt` lists every package version of the environments in which the runs were fine-tuned and
scored. Experiment one used Transformers 4.51.3, and experiments two and three used Transformers 4.57.1 for the
vision-language models.

The Slurm scripts and some default paths are written for the cluster where the runs were made. Its folders appear
as `/path/to/...`. Change them to your own paths before running.

## Citation

```bibtex
@article{campbell2026characterizationbench,
  title   = {Language models infer atomic structures from multimodal characterization data},
  author  = {Campbell, Charles Rhys and Ajith, Akshaya and Waje, Anuj and Lee, Jaehyung and Choudhary, Kamal},
  year    = {2026}
}
```

## License

Code and datasets: [Apache License 2.0](LICENSE).
