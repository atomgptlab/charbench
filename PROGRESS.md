# Progress of the experiment runs

Written by `results/progress/make_progress_page.py` on 2026-12-22 at 12:27.

## Hypotheses and results so far

Interim results as of 2026-12-11, from the 382 complete runs of EXP1 and EXP2 (`results/database/analysis_report.txt`). Each setting has one training run and many runs are still missing. A pair is two runs that are equal in everything except the one thing named, and the percentages are the share of pairs in which the named change gives the better value. The ccRMSD value is the root mean square of the error over the test set, and the median ccRMSD is the median of that error, which a few very bad predictions do not move.

| | question | hypothesis | result so far |
|---|---|---|---|
| 1 | Is a textual or a visual encoding of the characterization signal better? (EXP2) | Textual inputs improve reconstruction. | Mixed, and not supported overall. For the same vision model (23 pairs), the image gives the better ccRMSD value in 74% of pairs, the median ccRMSD shows no difference (44%), and the aligned-distance metrics are worse with the image (better in 22 to 26%). Text is better for STEM (median ccRMSD better with the image in 0 of 6 pairs) and the image is better for XRD (ccRMSD value better in 6 of 6 pairs). A vision model and its text model, both given text, do not differ on any of 34 metrics (48 pairs). |
| 2 | How does the number of parameters relate to accuracy? (EXP1) | Larger models are more accurate. | Supported. The median Spearman correlation between the ccRMSD value and the parameter count is -0.70 for the Qwen3 models (larger is better in 26 of 27 settings) and -0.80 for the Gemma-3 models (11 of 13 settings). The StructureMatcher match rate, the lattice errors and the XRD pattern distances show the same direction. The aligned-distance metrics show no trend with size. |
| 3 | Does the space group in the prompt improve CSP? (EXP1 and EXP2) | It improves CSP for every modality. | Supported on the metrics that are sensitive to symmetry and on the median ccRMSD, not on the ccRMSD value. Over 161 pairs, the StructureMatcher match rate improves in 96% of pairs (median +0.17), the space-group match rate in 98%, the lattice angle errors in 99% (by 5.1 to 7.7 degrees) and the median ccRMSD in 72%. The ccRMSD value improves in only 54%. The match rate improves in 91 to 100% of pairs in every one of the eight modalities. |
| 4 | Which modality improves CSP the most over the stoichiometry alone? (EXP1 and EXP2) | XRD and STEM, because they measure the atomic arrangement directly. | Supported. Averaged over 34 metrics, the signal as text improves 82% of pairs for STEM (12 pairs, 22 metrics significantly better) and 67% for XRD (28 pairs, 12 metrics significantly better). The other six modalities are between 41% and 51%, where 50% means no effect. The STEM result comes only from the EXP2 models, because the STEM runs of EXP1 are not complete. |

**Best single model so far, as a candidate baseline:** Qwen3-14B in EXP1. On the 12 combinations of modality and information configuration that all nine EXP1 models have finished, it has the lowest mean ccRMSD value (1.204 Å), the lowest mean median ccRMSD (0.618 Å) and the highest mean StructureMatcher match rate (36.0%). Qwen3-4B is a close second at a third of the size: on the 20 combinations shared by all models except Gemma-3-12B, its mean ccRMSD value is slightly lower (1.204 against 1.231 Å) and its match rate is lower (36.0% against 40.9%). Qwen3-14B has 20 of its 32 runs finished, so this can still change. The models of EXP2 train on fewer structures and cannot be ranked against those of EXP1. Among them, on XRD and STEM, Qwen3-VL-8B with the signal as an image has the lowest errors (mean ccRMSD value 0.948 Å over 4 runs), and Qwen3-8B is the best of the models given the signal as text (1.122 Å over 8 runs).

## Which runs are complete

✓ means the run is complete and - means the run is not complete. A run of EXP1 or EXP2 is complete when its predictions file and its misses file together hold one row per test record. A run of EXP3 is complete when its `samples/summary.json` exists.

| experiment | directory | complete runs |
|---|---|---|
| EXP1, model size ladders | `results/experiment_1` | 282 of 288 |
| EXP2, vision versus text | `results/experiment_3` | 240 of 240 |
| EXP3, error histograms from sampled structures | `results/experiment_2` | 56 of 56 |

## Dataset sizes

The number of crystal structures in the training, validation and test split of each modality, as the runs use them (`num_train`, `num_val` and `num_test` of the `config.json` of a run). Within one experiment the sizes are the same for every model and every information configuration.

### EXP1 dataset sizes (`datasets/experiment_1`)

| modality | training | validation | test | total |
|---|--:|--:|--:|--:|
| NQR | 8,769 | 1,096 | 1,097 | 10,962 |
| IR | 3,844 | 480 | 481 | 4,805 |
| Raman | 4,059 | 507 | 508 | 5,074 |
| INS | 11,395 | 1,424 | 1,425 | 14,244 |
| UV-Vis | 5,644 | 705 | 707 | 7,056 |
| eDOS | 12,800 | 1,600 | 1,600 | 16,000 |
| XRD | 12,800 | 1,600 | 1,600 | 16,000 |
| STEM | 2,805 | 350 | 352 | 3,507 |

### EXP2 dataset sizes (`datasets/experiment_3`)

| modality | training | validation | test | total |
|---|--:|--:|--:|--:|
| NQR | 2,805 | 350 | 352 | 3,507 |
| IR | 2,805 | 350 | 352 | 3,507 |
| Raman | 2,805 | 350 | 352 | 3,507 |
| INS | 2,805 | 350 | 352 | 3,507 |
| UV-Vis | 2,805 | 350 | 352 | 3,507 |
| eDOS | 2,805 | 350 | 352 | 3,507 |
| XRD | 2,805 | 350 | 352 | 3,507 |
| STEM | 2,805 | 350 | 352 | 3,507 |

### EXP3 dataset sizes

EXP3 trains no model. Each run takes the model that EXP1 trained on the dataset above and samples crystal structures for 10 materials of the EXP1 test split, until 30 sampled texts can be read as a crystal structure or 60 texts have been sampled for the material.

| modality | test materials sampled |
|---|--:|
| NQR | 10 |
| IR | 10 |
| Raman | 10 |
| INS | 10 |
| UV-Vis | 10 |
| eDOS | 10 |
| XRD | 10 |

## EXP1: model size ladders

| model | complete runs |
|---|---|
| Qwen3-0.6B-unsloth-bnb-4bit | 32 of 32 |
| Qwen3-1.7B-unsloth-bnb-4bit | 32 of 32 |
| Qwen3-4B-unsloth-bnb-4bit | 32 of 32 |
| Qwen3-8B-unsloth-bnb-4bit | 32 of 32 |
| Qwen3-14B-unsloth-bnb-4bit | 31 of 32 |
| gemma-3-270m-it-unsloth-bnb-4bit | 32 of 32 |
| gemma-3-1b-it-unsloth-bnb-4bit | 32 of 32 |
| gemma-3-4b-it-unsloth-bnb-4bit | 32 of 32 |
| gemma-3-12b-it-unsloth-bnb-4bit | 27 of 32 |

### Qwen3-0.6B-unsloth-bnb-4bit (32 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### Qwen3-1.7B-unsloth-bnb-4bit (32 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### Qwen3-4B-unsloth-bnb-4bit (32 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### Qwen3-8B-unsloth-bnb-4bit (32 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### Qwen3-14B-unsloth-bnb-4bit (31 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | - | ✓ | ✓ |

### gemma-3-270m-it-unsloth-bnb-4bit (32 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### gemma-3-1b-it-unsloth-bnb-4bit (32 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### gemma-3-4b-it-unsloth-bnb-4bit (32 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### gemma-3-12b-it-unsloth-bnb-4bit (27 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal | ✓ | ✓ | - | ✓ | ✓ | - | - | ✓ |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | - | ✓ | - | ✓ | ✓ |

## EXP2: vision versus text

The vision model with the signal as an image has no runs without a signal, because those would repeat the runs of the vision model with the signal as text.

| model | signal | complete runs |
|---|---|---|
| Qwen3-8B-unsloth-bnb-4bit | text model, signal as text | 32 of 32 |
| Qwen3-VL-8B-Instruct-unsloth-bnb-4bit | vision model, signal as text | 32 of 32 |
| Qwen3-VL-8B-Instruct-unsloth-bnb-4bit | vision model, signal as an image | 16 of 16 |
| Meta-Llama-3.1-8B-Instruct-bnb-4bit | text model, signal as text | 32 of 32 |
| Llama-3.2-11B-Vision-Instruct-unsloth-bnb-4bit | vision model, signal as text | 32 of 32 |
| Llama-3.2-11B-Vision-Instruct-unsloth-bnb-4bit | vision model, signal as an image | 16 of 16 |
| Mistral-Nemo-Instruct-2407-bnb-4bit | text model, signal as text | 32 of 32 |
| Pixtral-12B-2409-bnb-4bit | vision model, signal as text | 32 of 32 |
| Pixtral-12B-2409-bnb-4bit | vision model, signal as an image | 16 of 16 |

### Qwen3-8B-unsloth-bnb-4bit: text model, signal as text (32 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### Qwen3-VL-8B-Instruct-unsloth-bnb-4bit: vision model, signal as text (32 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### Qwen3-VL-8B-Instruct-unsloth-bnb-4bit: vision model, signal as an image (16 of 16)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### Meta-Llama-3.1-8B-Instruct-bnb-4bit: text model, signal as text (32 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### Llama-3.2-11B-Vision-Instruct-unsloth-bnb-4bit: vision model, signal as text (32 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### Llama-3.2-11B-Vision-Instruct-unsloth-bnb-4bit: vision model, signal as an image (16 of 16)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### Mistral-Nemo-Instruct-2407-bnb-4bit: text model, signal as text (32 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### Pixtral-12B-2409-bnb-4bit: vision model, signal as text (32 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### Pixtral-12B-2409-bnb-4bit: vision model, signal as an image (16 of 16)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

## EXP3: error histograms from sampled structures

| model | complete runs |
|---|---|
| Qwen3-4B-unsloth-bnb-4bit | 28 of 28 |
| gemma-3-4b-it-unsloth-bnb-4bit | 28 of 28 |

### Qwen3-4B-unsloth-bnb-4bit (28 of 28)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### gemma-3-4b-it-unsloth-bnb-4bit (28 of 28)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

## AtomBench metrics of the complete runs

One row per complete run of EXP1 and EXP2, read from the `atombench_metrics.json` of its run directory. A column name is the path of the number in the metrics of AtomBench. The sampled structures of EXP3 have not been scored with AtomBench.

### EXP1 metrics: Qwen3-0.6B-unsloth-bnb-4bit

| information configuration | modality | counts.n_test | counts.by_status.scored | ccRMSD.value | ccRMSD.mean | PDD.root_mean_square | RMSE.AtomGen.match_rate_test_set | RMSE.AtomGen.mean_cartesian_rms_angstrom | RMSE.strict.match_rate_test_set | RMSE.strict.mean_cartesian_rms_angstrom | space_group.match_rate_test_set | composition.match_rate_test_set | MAE.average_mae.a | MAE.average_mae.b | MAE.average_mae.c | MAE.average_mae.alpha | MAE.average_mae.beta | MAE.average_mae.gamma | KLD.a | KLD.b | KLD.c | KLD.alpha | KLD.beta | KLD.gamma | density.mean | volume_per_atom.mean | aligned.aligned_rmse.mean | aligned.chamfer.mean | aligned.hausdorff.mean | aligned.sinkhorn.mean | aligned.matched_fraction.mean | XRD.wasserstein.mean | XRD.rwp.mean |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| stoichiometry | NQR | 1097 | 1095 | 1.634 | 0.939 | 1.685 | 0.3282 | 0.1007 | 0.2543 | 0.02672 | 0.2908 | 0.9736 | 0.5457 | 0.8147 | 1.516 | 12.62 | 10.47 | 13.51 | 0.03211 | 0.03497 | 0.05514 | 0.02457 | 0.01886 | 0.03155 | 1.6 | 6.784 | 1.029 | 1.934 | 1.206 | 2.294 | 0.8765 | 3.685 | 1.121 |
| stoichiometry | IR | 481 | 480 | 1.368 | 1.157 | 1.494 | 0.1455 | 0.1769 | 0.0894 | 0.03169 | 0.1871 | 0.9543 | 0.6556 | 0.9537 | 2.857 | 14.46 | 14.25 | 21.96 | 0.02214 | 0.03288 | 0.1148 | 0.02793 | 0.03042 | 0.05859 | 1.641 | 6.28 | 1.335 | 2.313 | 1.613 | 3.285 | 0.7317 | 4.943 | 1.117 |
| stoichiometry | Raman | 508 | 503 | 1.159 | 0.9856 | 1.29 | 0.1417 | 0.1174 | 0.1102 | 0.04463 | 0.1476 | 0.6516 | 0.7024 | 0.9958 | 2.364 | 12.49 | 11.66 | 13.83 | 0.02217 | 0.02626 | 0.07291 | 0.02558 | 0.0223 | 0.03304 | 1.425 | 5.238 | 2.048 | 3.347 | 2.7 | 15.23 | 0.8131 | 3.887 | 1.054 |
| stoichiometry | INS | 1425 | 1423 | 1.004 | 0.8273 | 1.087 | 0.327 | 0.05956 | 0.28 | 0.01521 | 0.294 | 0.9761 | 0.5419 | 0.7585 | 1.528 | 14.43 | 13.63 | 16.04 | 0.01893 | 0.0281 | 0.06491 | 0.03348 | 0.03124 | 0.04299 | 1.372 | 3.795 | 0.9638 | 1.821 | 1.102 | 2.225 | 0.8065 | 3.744 | 1.128 |
| stoichiometry | UV-Vis | 707 | 707 | 1.342 | 1.004 | 1.44 | 0.2107 | 0.1192 | 0.1542 | 0.02628 | 0.1796 | 0.9477 | 0.7525 | 1.021 | 2.195 | 14.51 | 13.75 | 17.33 | 0.02675 | 0.03053 | 0.07477 | 0.0302 | 0.02777 | 0.04145 | 1.435 | 6.05 | 1.15 | 2.095 | 1.447 | 4.268 | 0.7705 | 3.813 | 1.113 |
| stoichiometry | eDOS | 1600 | 1598 | 1.294 | 0.9177 | 1.392 | 0.2669 | 0.05598 | 0.23 | 0.01945 | 0.2581 | 0.9419 | 0.6868 | 0.9141 | 2.03 | 15.26 | 13.17 | 15.96 | 0.02591 | 0.03203 | 0.09215 | 0.03398 | 0.02872 | 0.04071 | 1.391 | 5.113 | 1.093 | 2.029 | 1.285 | 3.105 | 0.7897 | 3.92 | 1.131 |
| stoichiometry | XRD | 1600 | 1596 | 21.04 | 1.332 | 21.05 | 0.3412 | 0.0809 | 0.28 | 0.02703 | 0.3131 | 0.9725 | 0.8456 | 1.028 | 1.986 | 12.24 | 9.833 | 13.3 | 0.08188 | 0.08532 | 0.1296 | 0.026 | 0.02087 | 0.03196 | 1.098 | 1.631e+04 | 1.17 | 2.156 | 1.39 | 3.245 | 0.8664 | 3.53 | 1.094 |
| stoichiometry | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | NQR | 1097 | 1097 | 1.584 | 0.8949 | 1.633 | 0.5953 | 0.1044 | 0.4603 | 0.03845 | 0.5561 | 0.9845 | 0.4463 | 0.5693 | 0.9677 | 7.277 | 6.384 | 5.489 | 0.02785 | 0.02285 | 0.0281 | 0.01364 | 0.01237 | 0.01062 | 1.469 | 7.082 | 0.9585 | 1.797 | 1.146 | 2.287 | 0.9266 | 3.436 | 1.097 |
| stoichiometry + space group | IR | 481 | 480 | 1.415 | 1.17 | 1.516 | 0.2266 | 0.1783 | 0.1455 | 0.044 | 0.2744 | 0.9501 | 0.6066 | 0.8812 | 2.192 | 10.33 | 8.624 | 13.83 | 0.01951 | 0.02783 | 0.06986 | 0.01949 | 0.01689 | 0.03285 | 1.959 | 7.309 | 1.216 | 2.129 | 1.466 | 3.156 | 0.7523 | 4.582 | 1.12 |
| stoichiometry + space group | Raman | 508 | 505 | 1.331 | 1.094 | 1.449 | 0.1968 | 0.1227 | 0.1516 | 0.03779 | 0.2717 | 0.6319 | 0.6817 | 0.8276 | 1.888 | 6.402 | 6.143 | 7.433 | 0.01925 | 0.01868 | 0.05511 | 0.01167 | 0.01135 | 0.01378 | 1.682 | 6.243 | 1.662 | 2.927 | 2.236 | 10.23 | 0.9033 | 4.4 | 1.081 |
| stoichiometry + space group | INS | 1425 | 1422 | 0.8743 | 0.5985 | 0.9486 | 0.6533 | 0.06708 | 0.5593 | 0.01954 | 0.6154 | 0.9684 | 0.3292 | 0.3779 | 0.802 | 5.269 | 5.081 | 4.776 | 0.01107 | 0.01162 | 0.03099 | 0.01075 | 0.01131 | 0.01054 | 0.996 | 3.102 | 0.9429 | 1.743 | 1.147 | 3.238 | 0.9486 | 2.751 | 0.9908 |
| stoichiometry + space group | UV-Vis | 707 | 707 | 1.499 | 1.271 | 1.638 | 0.116 | 0.2041 | 0.06223 | 0.01821 | 0.1315 | 0.86 | 0.8898 | 1.363 | 2.584 | 11.12 | 9.999 | 17.18 | 0.02634 | 0.03396 | 0.07864 | 0.02019 | 0.01722 | 0.03229 | 1.886 | 6.932 | 0.9743 | 1.82 | 1.179 | 2.636 | 0.6578 | 4.419 | 1.159 |
| stoichiometry + space group | eDOS | 1600 | 1594 | 1.034 | 0.7108 | 1.112 | 0.5238 | 0.0756 | 0.4387 | 0.02484 | 0.5544 | 0.9375 | 0.4361 | 0.5318 | 1.029 | 6.247 | 5.284 | 6.147 | 0.01525 | 0.01708 | 0.02678 | 0.01294 | 0.01208 | 0.01413 | 1.388 | 3.853 | 1.204 | 2.166 | 1.494 | 4.916 | 0.9367 | 3.201 | 1.046 |
| stoichiometry + space group | XRD | 1600 | 1599 | 1.64 | 0.7226 | 1.683 | 0.5906 | 0.08868 | 0.4725 | 0.0295 | 0.5975 | 0.9794 | 0.4017 | 0.4419 | 0.9088 | 5.516 | 4.856 | 4.609 | 0.01679 | 0.01612 | 0.03326 | 0.01124 | 0.01102 | 0.009794 | 1.04 | 8.919 | 1.108 | 2.018 | 1.368 | 3.807 | 0.9517 | 3.345 | 1.046 |
| stoichiometry + space group | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | NQR | 1097 | 1096 | 1.599 | 0.9813 | 1.659 | 0.3473 | 0.1062 | 0.2717 | 0.03903 | 0.3227 | 0.9736 | 0.5588 | 0.8075 | 1.337 | 11.11 | 9.378 | 13.27 | 0.02995 | 0.03337 | 0.04482 | 0.02108 | 0.01678 | 0.02852 | 1.324 | 7.45 | 1.007 | 1.892 | 1.178 | 2.26 | 0.8769 | 3.754 | 1.142 |
| stoichiometry + signal | IR | 481 | 402 | 2.076 | 1.214 | 2.173 | 0.1123 | 0.1742 | 0.07069 | 0.04103 | 0.1455 | 0.7609 | 0.6514 | 1.108 | 4.163 | 13.16 | 12.27 | 17.85 | 0.02267 | 0.06539 | 0.2334 | 0.02505 | 0.02416 | 0.04493 | 1.834 | 11.51 | 1.999 | 3.152 | 2.534 | 6.574 | 0.7838 | 4.401 | 1.108 |
| stoichiometry + signal | Raman | 508 | 420 | 2.327 | 2.051 | 2.429 | 0 | - | 0 | - | 0.005906 | 0.06693 | 1.379 | 2.28 | 4.75 | 28.11 | 26.25 | 27.26 | 0.0382 | 0.04823 | 0.08233 | 0.01909 | 0.01691 | 0.02524 | 6.142 | 11.04 | 0.5214 | 0.977 | 0.5957 | 1.925 | 0.3342 | 5.894 | 1.127 |
| stoichiometry + signal | INS | 1425 | 1423 | 0.8865 | 0.6883 | 0.9712 | 0.4596 | 0.05516 | 0.4 | 0.01573 | 0.3916 | 0.9796 | 0.4373 | 0.5734 | 1.205 | 9.958 | 9.426 | 11.72 | 0.0155 | 0.0209 | 0.04853 | 0.0214 | 0.02123 | 0.0299 | 1.105 | 3.221 | 0.9233 | 1.727 | 1.097 | 2.479 | 0.8784 | 3.205 | 1.076 |
| stoichiometry + signal | UV-Vis | 707 | 663 | 3.163 | 1.415 | 3.24 | 0.09618 | 0.1944 | 0.05658 | 0.04038 | 0.06789 | 0.7878 | 0.9819 | 1.482 | 2.692 | 14.85 | 14.05 | 21.61 | 0.04572 | 0.05054 | 0.1129 | 0.02732 | 0.02668 | 0.05621 | 1.772 | 31.05 | 1.079 | 1.977 | 1.31 | 3.019 | 0.6468 | 4.383 | 1.165 |
| stoichiometry + signal | eDOS | 1600 | 1567 | 1.307 | 0.9367 | 1.413 | 0.2556 | 0.0541 | 0.225 | 0.02292 | 0.2475 | 0.9419 | 0.7066 | 0.9949 | 2.125 | 12.83 | 11.04 | 13.9 | 0.02707 | 0.03494 | 0.1052 | 0.02863 | 0.02387 | 0.03299 | 1.351 | 5.221 | 1.105 | 2.031 | 1.309 | 3.226 | 0.7948 | 3.98 | 1.131 |
| stoichiometry + signal | XRD | 1600 | 1572 | 1.693 | 0.9779 | 1.77 | 0.2963 | 0.08639 | 0.24 | 0.02488 | 0.2769 | 0.9681 | 0.5974 | 0.867 | 1.268 | 12.27 | 10.08 | 13.65 | 0.02443 | 0.03335 | 0.04297 | 0.0273 | 0.02275 | 0.03187 | 2.042 | 9.866 | 1.023 | 1.914 | 1.195 | 2.596 | 0.8154 | 3.634 | 1.058 |
| stoichiometry + signal | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | NQR | 1097 | 1095 | 1.705 | 0.8747 | 1.745 | 0.6117 | 0.0907 | 0.4913 | 0.03396 | 0.5779 | 0.9763 | 0.44 | 0.5357 | 0.99 | 7.451 | 6.158 | 5.625 | 0.03003 | 0.02386 | 0.03115 | 0.01476 | 0.01251 | 0.01132 | 1.28 | 7.576 | 0.9572 | 1.789 | 1.147 | 2.386 | 0.9466 | 3.253 | 1.061 |
| stoichiometry + signal + space group | IR | 481 | 467 | 1.438 | 1.171 | 1.551 | 0.1975 | 0.1886 | 0.1206 | 0.03503 | 0.237 | 0.8753 | 0.5794 | 0.8213 | 2.153 | 8.39 | 6.964 | 12.53 | 0.01778 | 0.02464 | 0.06621 | 0.01361 | 0.01192 | 0.03151 | 1.549 | 7.653 | 1.401 | 2.436 | 1.738 | 3.837 | 0.7976 | 4.466 | 1.122 |
| stoichiometry + signal + space group | Raman | 508 | 450 | 1.659 | 1.389 | 1.806 | 0.04331 | 0.09621 | 0.03937 | 0.06777 | 0.08465 | 0.4587 | 1.031 | 1.663 | 3.053 | 11.85 | 12.2 | 16.64 | 0.03229 | 0.03218 | 0.07252 | 0.01732 | 0.01659 | 0.0269 | 3.117 | 7.029 | 0.9406 | 1.732 | 1.179 | 3.607 | 0.5667 | 4.738 | 1.121 |
| stoichiometry + signal + space group | INS | 1425 | 1412 | 0.7834 | 0.5577 | 0.8573 | 0.6512 | 0.06119 | 0.5642 | 0.01722 | 0.6119 | 0.9579 | 0.2795 | 0.3398 | 0.7412 | 4.995 | 4.642 | 4.162 | 0.007142 | 0.009333 | 0.02575 | 0.01032 | 0.01043 | 0.009117 | 1.397 | 2.799 | 0.9516 | 1.749 | 1.161 | 3.231 | 0.9561 | 2.751 | 0.9701 |
| stoichiometry + signal + space group | UV-Vis | 707 | 681 | 1.307 | 0.9967 | 1.399 | 0.3083 | 0.1067 | 0.2376 | 0.03554 | 0.3465 | 0.884 | 0.6133 | 0.7544 | 1.469 | 7.481 | 6.527 | 7.878 | 0.02282 | 0.02156 | 0.04128 | 0.01402 | 0.01298 | 0.01601 | 2.143 | 6.353 | 1.262 | 2.28 | 1.61 | 5.453 | 0.8696 | 3.704 | 1.103 |
| stoichiometry + signal + space group | eDOS | 1600 | 1591 | 1.251 | 0.8113 | 1.346 | 0.4756 | 0.07716 | 0.3969 | 0.02596 | 0.5175 | 0.9569 | 0.4866 | 0.5856 | 1.285 | 6.246 | 6.006 | 6.502 | 0.02023 | 0.01878 | 0.06164 | 0.01247 | 0.01374 | 0.01465 | 1.283 | 4.812 | 1.198 | 2.162 | 1.481 | 4.622 | 0.9054 | 3.429 | 1.089 |
| stoichiometry + signal + space group | XRD | 1600 | 1600 | 1.554 | 0.7711 | 1.625 | 0.5238 | 0.1025 | 0.4119 | 0.03316 | 0.505 | 0.9894 | 0.3888 | 0.5019 | 0.8252 | 6.143 | 5.278 | 5.909 | 0.01468 | 0.01718 | 0.0283 | 0.01278 | 0.01216 | 0.01263 | 1.22 | 8.534 | 1.139 | 2.081 | 1.376 | 3.475 | 0.913 | 3.061 | 0.9137 |
| stoichiometry + signal + space group | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |

### EXP1 metrics: Qwen3-1.7B-unsloth-bnb-4bit

| information configuration | modality | counts.n_test | counts.by_status.scored | ccRMSD.value | ccRMSD.mean | PDD.root_mean_square | RMSE.AtomGen.match_rate_test_set | RMSE.AtomGen.mean_cartesian_rms_angstrom | RMSE.strict.match_rate_test_set | RMSE.strict.mean_cartesian_rms_angstrom | space_group.match_rate_test_set | composition.match_rate_test_set | MAE.average_mae.a | MAE.average_mae.b | MAE.average_mae.c | MAE.average_mae.alpha | MAE.average_mae.beta | MAE.average_mae.gamma | KLD.a | KLD.b | KLD.c | KLD.alpha | KLD.beta | KLD.gamma | density.mean | volume_per_atom.mean | aligned.aligned_rmse.mean | aligned.chamfer.mean | aligned.hausdorff.mean | aligned.sinkhorn.mean | aligned.matched_fraction.mean | XRD.wasserstein.mean | XRD.rwp.mean |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| stoichiometry | NQR | 1097 | 1097 | 1.542 | 0.8846 | 1.591 | 0.3391 | 0.0964 | 0.2726 | 0.03495 | 0.2908 | 0.9891 | 0.541 | 0.7888 | 1.318 | 12.43 | 10.43 | 12.59 | 0.02755 | 0.0323 | 0.04571 | 0.02405 | 0.0186 | 0.02765 | 1.344 | 6.687 | 0.9523 | 1.796 | 1.115 | 2.136 | 0.8665 | 3.503 | 1.118 |
| stoichiometry | IR | 481 | 481 | 1.173 | 0.9138 | 1.273 | 0.2412 | 0.1477 | 0.1684 | 0.0328 | 0.2557 | 0.9709 | 0.5678 | 0.8047 | 2.351 | 12.94 | 11.27 | 17.47 | 0.02325 | 0.02937 | 0.08508 | 0.02574 | 0.02262 | 0.04825 | 1.236 | 5.424 | 1.295 | 2.235 | 1.58 | 3.442 | 0.7794 | 3.901 | 1.066 |
| stoichiometry | Raman | 508 | 469 | 1.771 | 1.599 | 1.857 | 0.007874 | 0.3132 | 0 | - | 0.02756 | 0.1358 | 1.698 | 2.642 | 5.649 | 19.86 | 20.35 | 21.39 | 0.04083 | 0.04574 | 0.1251 | 0.01504 | 0.01272 | 0.02124 | 4.614 | 7.725 | 0.4308 | 0.8306 | 0.4618 | 0.7409 | 0.2931 | 5.11 | 1.055 |
| stoichiometry | INS | 1425 | 1424 | 0.8043 | 0.61 | 0.8797 | 0.4505 | 0.05552 | 0.3923 | 0.01511 | 0.3818 | 0.9818 | 0.4322 | 0.5468 | 1.182 | 11.06 | 10.52 | 11.98 | 0.01579 | 0.0197 | 0.05057 | 0.02443 | 0.02305 | 0.03127 | 0.9176 | 2.579 | 0.9284 | 1.723 | 1.112 | 2.651 | 0.8861 | 3.003 | 1.01 |
| stoichiometry | UV-Vis | 707 | 702 | 1.225 | 0.9381 | 1.327 | 0.2093 | 0.09543 | 0.1754 | 0.03852 | 0.1881 | 0.9477 | 0.7453 | 0.969 | 1.999 | 13.07 | 12.63 | 16.26 | 0.02712 | 0.03012 | 0.06435 | 0.0262 | 0.02451 | 0.0395 | 1.213 | 5.494 | 1.169 | 2.146 | 1.472 | 4.465 | 0.7889 | 3.633 | 1.102 |
| stoichiometry | eDOS | 1600 | 1600 | 1.309 | 0.9269 | 1.406 | 0.2619 | 0.06508 | 0.2213 | 0.02061 | 0.2431 | 0.9631 | 0.6943 | 0.9427 | 2.175 | 15.45 | 13.64 | 15.18 | 0.02706 | 0.03357 | 0.09503 | 0.03325 | 0.02836 | 0.0363 | 1.598 | 4.953 | 1.128 | 2.074 | 1.324 | 3.189 | 0.7933 | 3.976 | 1.127 |
| stoichiometry | XRD | 1600 | 1599 | 1.708 | 0.8064 | 1.756 | 0.3356 | 0.06966 | 0.2869 | 0.02648 | 0.3262 | 0.9825 | 0.5677 | 0.7208 | 1.478 | 12.88 | 10.49 | 13.47 | 0.02494 | 0.03187 | 0.05739 | 0.02842 | 0.02357 | 0.03391 | 0.9542 | 9.165 | 1.158 | 2.142 | 1.369 | 3.248 | 0.8768 | 3.464 | 1.085 |
| stoichiometry | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | NQR | 1097 | 1095 | 1.749 | 0.9286 | 1.787 | 0.5907 | 0.09248 | 0.4695 | 0.04075 | 0.5779 | 0.9845 | 0.4885 | 0.6203 | 1.042 | 6.17 | 5.15 | 5.011 | 0.03316 | 0.03084 | 0.03355 | 0.01092 | 0.009011 | 0.009153 | 1.654 | 7.757 | 0.9536 | 1.786 | 1.131 | 2.288 | 0.9269 | 3.455 | 1.099 |
| stoichiometry + space group | IR | 481 | 477 | 1.307 | 0.9941 | 1.395 | 0.3638 | 0.1244 | 0.2661 | 0.02595 | 0.3784 | 0.9023 | 0.4333 | 0.5652 | 1.318 | 6.445 | 5.483 | 7.936 | 0.0142 | 0.01823 | 0.03804 | 0.01105 | 0.009957 | 0.01756 | 1.721 | 5.949 | 1.401 | 2.395 | 1.746 | 4.378 | 0.88 | 3.811 | 1.026 |
| stoichiometry + space group | Raman | 508 | 508 | 1.699 | 1.43 | 1.813 | 0.1319 | 0.1187 | 0.09842 | 0.03454 | 0.1968 | 0.7126 | 0.6647 | 1.059 | 1.906 | 7.731 | 6.32 | 10.1 | 0.0214 | 0.02408 | 0.04445 | 0.01351 | 0.01095 | 0.01799 | 1.877 | 10.25 | 1.131 | 2.034 | 1.464 | 5.09 | 0.6566 | 4.717 | 1.109 |
| stoichiometry + space group | INS | 1425 | 1423 | 0.8163 | 0.5932 | 0.8876 | 0.6702 | 0.06149 | 0.5818 | 0.01936 | 0.6253 | 0.9839 | 0.3066 | 0.3566 | 0.7447 | 5.09 | 5.019 | 4.962 | 0.007718 | 0.008868 | 0.02492 | 0.01037 | 0.01111 | 0.01159 | 0.9176 | 3.222 | 0.8963 | 1.65 | 1.1 | 3.021 | 0.947 | 2.755 | 0.9962 |
| stoichiometry + space group | UV-Vis | 707 | 707 | 1.351 | 1.06 | 1.446 | 0.2306 | 0.1256 | 0.1754 | 0.03594 | 0.2546 | 0.9604 | 0.6919 | 0.9963 | 2.129 | 10.62 | 10.17 | 13.11 | 0.02172 | 0.02707 | 0.07768 | 0.01672 | 0.0154 | 0.01841 | 1.584 | 6.695 | 0.9847 | 1.816 | 1.21 | 3.166 | 0.7136 | 3.812 | 1.145 |
| stoichiometry + space group | eDOS | 1600 | 1587 | 1.101 | 0.7647 | 1.195 | 0.5256 | 0.08144 | 0.4275 | 0.02495 | 0.5437 | 0.9637 | 0.4437 | 0.5615 | 1.014 | 5.827 | 5.401 | 6.096 | 0.01601 | 0.0169 | 0.02601 | 0.01135 | 0.01179 | 0.01355 | 1.034 | 4.434 | 1.206 | 2.17 | 1.484 | 4.563 | 0.9189 | 3.355 | 1.06 |
| stoichiometry + space group | XRD | 1600 | 1599 | 1.717 | 0.9169 | 1.773 | 0.4681 | 0.09065 | 0.3613 | 0.02793 | 0.5262 | 0.9769 | 0.5171 | 0.688 | 1.429 | 7.038 | 6.335 | 6.852 | 0.01949 | 0.0237 | 0.05664 | 0.01389 | 0.01404 | 0.01473 | 1.637 | 10.08 | 1.127 | 2.063 | 1.361 | 3.303 | 0.8881 | 3.904 | 1.136 |
| stoichiometry + space group | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | NQR | 1097 | 1093 | 1.573 | 0.8793 | 1.625 | 0.3747 | 0.07986 | 0.3072 | 0.02849 | 0.3364 | 0.9763 | 0.5247 | 0.7127 | 1.501 | 10.22 | 9.031 | 12.14 | 0.02837 | 0.0314 | 0.05619 | 0.0193 | 0.01597 | 0.02642 | 1.095 | 7.058 | 1.013 | 1.897 | 1.205 | 2.424 | 0.9074 | 3.524 | 1.09 |
| stoichiometry + signal | IR | 481 | 476 | 1.222 | 1.005 | 1.355 | 0.2017 | 0.1514 | 0.1414 | 0.04349 | 0.2225 | 0.9335 | 0.563 | 0.7556 | 2.177 | 12.48 | 10.52 | 16.22 | 0.01987 | 0.02269 | 0.08398 | 0.02516 | 0.02176 | 0.04175 | 1.382 | 5.427 | 1.334 | 2.27 | 1.603 | 3.564 | 0.777 | 4.112 | 1.093 |
| stoichiometry + signal | Raman | 508 | 500 | 1.432 | 1.209 | 1.577 | 0.1043 | 0.1482 | 0.0748 | 0.04069 | 0.1358 | 0.752 | 0.8545 | 1.165 | 2.693 | 14.44 | 13.97 | 17.74 | 0.03039 | 0.02978 | 0.07213 | 0.02965 | 0.02737 | 0.0432 | 2.67 | 6.891 | 1.238 | 2.222 | 1.622 | 5.924 | 0.7034 | 3.921 | 1.097 |
| stoichiometry + signal | INS | 1425 | 1417 | 0.9543 | 0.7165 | 1.047 | 0.4316 | 0.05156 | 0.3782 | 0.0166 | 0.3642 | 0.9754 | 0.4184 | 0.5719 | 1.146 | 11.4 | 10.63 | 12.71 | 0.01417 | 0.0202 | 0.04072 | 0.02573 | 0.02382 | 0.03158 | 1.116 | 3.49 | 0.9386 | 1.754 | 1.102 | 2.388 | 0.855 | 3.25 | 1.061 |
| stoichiometry + signal | UV-Vis | 707 | 704 | 1.566 | 1.172 | 1.685 | 0.1598 | 0.1666 | 0.1075 | 0.03923 | 0.1344 | 0.9307 | 0.8361 | 1.201 | 2.535 | 15.6 | 14.38 | 20.17 | 0.03004 | 0.03369 | 0.09797 | 0.03148 | 0.02934 | 0.04992 | 1.651 | 7.666 | 1.04 | 1.908 | 1.272 | 3.247 | 0.682 | 4.381 | 1.151 |
| stoichiometry + signal | eDOS | 1600 | 1597 | 1.217 | 0.8353 | 1.303 | 0.285 | 0.06331 | 0.2481 | 0.02187 | 0.2762 | 0.9825 | 0.6495 | 0.8163 | 1.714 | 13.48 | 12.24 | 14.09 | 0.02569 | 0.02932 | 0.0562 | 0.03045 | 0.02629 | 0.03523 | 1.117 | 4.55 | 1.148 | 2.128 | 1.358 | 3.275 | 0.8189 | 3.596 | 1.105 |
| stoichiometry + signal | XRD | 1600 | 1596 | 1.6 | 0.8075 | 1.66 | 0.3744 | 0.07319 | 0.3206 | 0.02351 | 0.3419 | 0.9788 | 0.476 | 0.5893 | 1.072 | 9.265 | 7.784 | 9.592 | 0.0209 | 0.02404 | 0.03521 | 0.01819 | 0.01585 | 0.02132 | 1.107 | 8.885 | 1.038 | 1.928 | 1.224 | 2.84 | 0.8536 | 3.151 | 0.9675 |
| stoichiometry + signal | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | NQR | 1097 | 1095 | 1.821 | 1.187 | 1.874 | 0.4211 | 0.1249 | 0.3081 | 0.04746 | 0.4403 | 0.9508 | 0.6363 | 0.8458 | 1.542 | 8.978 | 7.48 | 6.631 | 0.037 | 0.03386 | 0.05417 | 0.01691 | 0.01411 | 0.01166 | 2.227 | 9.074 | 0.9458 | 1.777 | 1.102 | 2.05 | 0.8543 | 4.274 | 1.186 |
| stoichiometry + signal + space group | IR | 481 | 480 | 1.162 | 0.8989 | 1.263 | 0.341 | 0.1138 | 0.2536 | 0.0295 | 0.3825 | 0.9459 | 0.4588 | 0.6 | 1.484 | 7.578 | 6.592 | 9.296 | 0.01409 | 0.01794 | 0.034 | 0.01296 | 0.01215 | 0.02039 | 1.138 | 5.382 | 1.418 | 2.424 | 1.757 | 4.418 | 0.875 | 3.751 | 1.069 |
| stoichiometry + signal + space group | Raman | 508 | 502 | 1.492 | 1.246 | 1.625 | 0.1063 | 0.1339 | 0.09252 | 0.093 | 0.1437 | 0.7244 | 0.8506 | 1.313 | 3.112 | 9.604 | 8.854 | 11.64 | 0.025 | 0.02711 | 0.1309 | 0.01437 | 0.01259 | 0.01875 | 1.842 | 8.263 | 0.9593 | 1.748 | 1.23 | 4.022 | 0.6063 | 4.252 | 1.119 |
| stoichiometry + signal + space group | INS | 1425 | 1418 | 0.9555 | 0.7391 | 1.032 | 0.5719 | 0.06809 | 0.4835 | 0.02115 | 0.5375 | 0.9719 | 0.4046 | 0.491 | 0.9931 | 6.017 | 5.893 | 5.264 | 0.01116 | 0.0131 | 0.03869 | 0.01196 | 0.01298 | 0.01074 | 1.226 | 4.145 | 1.02 | 1.907 | 1.219 | 2.84 | 0.9112 | 3.345 | 1.113 |
| stoichiometry + signal + space group | UV-Vis | 707 | 704 | 1.414 | 1.075 | 1.504 | 0.3154 | 0.1184 | 0.2475 | 0.04384 | 0.3522 | 0.9463 | 0.6188 | 0.7765 | 1.506 | 8.605 | 8.112 | 9.792 | 0.02107 | 0.02128 | 0.04014 | 0.01622 | 0.0161 | 0.02168 | 1.562 | 7.386 | 1.211 | 2.212 | 1.519 | 4.707 | 0.8244 | 3.764 | 1.126 |
| stoichiometry + signal + space group | eDOS | 1600 | 1594 | 1.049 | 0.6507 | 1.116 | 0.56 | 0.07369 | 0.4756 | 0.02487 | 0.6106 | 0.9606 | 0.4332 | 0.5134 | 1.002 | 5.66 | 5.075 | 5.726 | 0.01699 | 0.01594 | 0.02665 | 0.01174 | 0.01101 | 0.01321 | 0.8953 | 4.04 | 1.218 | 2.194 | 1.513 | 4.93 | 0.9491 | 3.077 | 1.022 |
| stoichiometry + signal + space group | XRD | 1600 | 1596 | 1.844 | 1.031 | 1.895 | 0.4188 | 0.1007 | 0.3206 | 0.02361 | 0.4375 | 0.9756 | 0.6017 | 0.7916 | 1.45 | 7.869 | 6.519 | 7.656 | 0.02211 | 0.0269 | 0.05222 | 0.0159 | 0.01429 | 0.01449 | 1.754 | 11.18 | 1.082 | 2.005 | 1.279 | 2.877 | 0.8527 | 4.141 | 1.162 |
| stoichiometry + signal + space group | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |

### EXP1 metrics: Qwen3-4B-unsloth-bnb-4bit

| information configuration | modality | counts.n_test | counts.by_status.scored | ccRMSD.value | ccRMSD.mean | PDD.root_mean_square | RMSE.AtomGen.match_rate_test_set | RMSE.AtomGen.mean_cartesian_rms_angstrom | RMSE.strict.match_rate_test_set | RMSE.strict.mean_cartesian_rms_angstrom | space_group.match_rate_test_set | composition.match_rate_test_set | MAE.average_mae.a | MAE.average_mae.b | MAE.average_mae.c | MAE.average_mae.alpha | MAE.average_mae.beta | MAE.average_mae.gamma | KLD.a | KLD.b | KLD.c | KLD.alpha | KLD.beta | KLD.gamma | density.mean | volume_per_atom.mean | aligned.aligned_rmse.mean | aligned.chamfer.mean | aligned.hausdorff.mean | aligned.sinkhorn.mean | aligned.matched_fraction.mean | XRD.wasserstein.mean | XRD.rwp.mean |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| stoichiometry | NQR | 1097 | 1095 | 1.224 | 0.7909 | 1.282 | 0.3583 | 0.08473 | 0.2999 | 0.03115 | 0.3136 | 0.9872 | 0.4733 | 0.7315 | 1.327 | 11.23 | 9.545 | 13.96 | 0.01924 | 0.02816 | 0.04844 | 0.02131 | 0.0172 | 0.03103 | 1.054 | 5.274 | 0.9492 | 1.788 | 1.117 | 2.113 | 0.8795 | 3.381 | 1.109 |
| stoichiometry | IR | 481 | 480 | 1.087 | 0.875 | 1.199 | 0.2328 | 0.1441 | 0.1601 | 0.03431 | 0.2474 | 0.9667 | 0.5722 | 0.8686 | 2.116 | 12.22 | 10.73 | 17.41 | 0.01909 | 0.02626 | 0.07015 | 0.02349 | 0.02116 | 0.0466 | 1.169 | 4.595 | 1.275 | 2.195 | 1.528 | 3.137 | 0.7631 | 3.968 | 1.083 |
| stoichiometry | Raman | 508 | 507 | 1.186 | 1.041 | 1.349 | 0.1142 | 0.09187 | 0.09842 | 0.04807 | 0.1339 | 0.8602 | 0.8876 | 1.255 | 2.665 | 15.1 | 14.29 | 17.61 | 0.02688 | 0.0293 | 0.08605 | 0.0299 | 0.02686 | 0.04196 | 1.474 | 5.401 | 1.154 | 2.076 | 1.508 | 5.649 | 0.6953 | 3.881 | 1.105 |
| stoichiometry | INS | 1425 | 1424 | 0.8278 | 0.6495 | 0.9143 | 0.433 | 0.04796 | 0.3853 | 0.01478 | 0.3747 | 0.9804 | 0.4347 | 0.6054 | 1.286 | 11.63 | 11.17 | 12.61 | 0.01419 | 0.02126 | 0.05439 | 0.02666 | 0.02544 | 0.03292 | 0.7909 | 2.708 | 0.893 | 1.664 | 1.062 | 2.395 | 0.8549 | 3.011 | 1.036 |
| stoichiometry | UV-Vis | 707 | 706 | 1.165 | 0.8475 | 1.259 | 0.2532 | 0.1219 | 0.1924 | 0.03459 | 0.2263 | 0.9364 | 0.7429 | 0.9269 | 1.967 | 12.33 | 11.67 | 14.91 | 0.02812 | 0.02818 | 0.06134 | 0.02432 | 0.02236 | 0.03497 | 1.071 | 4.772 | 1.136 | 2.069 | 1.442 | 4.486 | 0.7939 | 3.411 | 1.082 |
| stoichiometry | eDOS | 1600 | 1596 | 1.151 | 0.7346 | 1.225 | 0.33 | 0.05232 | 0.2925 | 0.02042 | 0.32 | 0.9812 | 0.6259 | 0.776 | 1.575 | 12.01 | 10.09 | 11.81 | 0.02618 | 0.03118 | 0.05557 | 0.02648 | 0.02094 | 0.02735 | 0.8413 | 4.322 | 1.122 | 2.055 | 1.354 | 3.708 | 0.8554 | 3.251 | 1.046 |
| stoichiometry | XRD | 1600 | 1599 | 2.803 | 0.8683 | 2.832 | 0.3088 | 0.05699 | 0.2725 | 0.02077 | 0.305 | 0.9925 | 0.6058 | 0.8417 | 1.591 | 12.51 | 10.02 | 13.46 | 0.02953 | 0.03844 | 0.06463 | 0.0273 | 0.02158 | 0.03223 | 0.9185 | 23.38 | 1.123 | 2.076 | 1.318 | 2.969 | 0.8485 | 3.51 | 1.089 |
| stoichiometry | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | NQR | 1097 | 1096 | 1.295 | 0.6436 | 1.335 | 0.6928 | 0.06916 | 0.5916 | 0.02814 | 0.68 | 0.9809 | 0.3153 | 0.389 | 0.7291 | 5.608 | 4.68 | 3.914 | 0.01531 | 0.01385 | 0.02107 | 0.01066 | 0.009273 | 0.008343 | 0.7829 | 5.33 | 0.8946 | 1.672 | 1.079 | 2.471 | 0.9708 | 2.667 | 0.9352 |
| stoichiometry + space group | IR | 481 | 481 | 1.239 | 0.9513 | 1.332 | 0.3098 | 0.1301 | 0.2349 | 0.0398 | 0.3763 | 0.9543 | 0.5518 | 0.7718 | 1.925 | 7.436 | 6.368 | 8.92 | 0.01823 | 0.02455 | 0.05988 | 0.01165 | 0.009984 | 0.01637 | 1.441 | 6.145 | 1.337 | 2.306 | 1.657 | 3.576 | 0.805 | 4.014 | 1.096 |
| stoichiometry + space group | Raman | 508 | 504 | 1.101 | 0.9394 | 1.237 | 0.187 | 0.1242 | 0.1457 | 0.05643 | 0.3012 | 0.7795 | 0.6205 | 0.7933 | 2.098 | 7.182 | 6.731 | 9.11 | 0.01471 | 0.01485 | 0.1126 | 0.01229 | 0.01163 | 0.01793 | 1.285 | 4.801 | 1.627 | 2.867 | 2.173 | 10.14 | 0.8813 | 3.85 | 1.084 |
| stoichiometry + space group | INS | 1425 | 1424 | 0.774 | 0.565 | 0.8444 | 0.6568 | 0.05706 | 0.5775 | 0.01927 | 0.6344 | 0.9621 | 0.324 | 0.3735 | 0.7732 | 4.808 | 4.903 | 4.637 | 0.009592 | 0.0107 | 0.02607 | 0.009671 | 0.01125 | 0.01025 | 0.9496 | 2.893 | 0.9488 | 1.745 | 1.152 | 3.089 | 0.9495 | 2.718 | 0.9965 |
| stoichiometry + space group | UV-Vis | 707 | 699 | 1.466 | 1.181 | 1.563 | 0.1598 | 0.1629 | 0.1103 | 0.04883 | 0.2051 | 0.8967 | 0.9337 | 1.447 | 2.414 | 11.48 | 10.06 | 12.74 | 0.02762 | 0.03395 | 0.08294 | 0.01674 | 0.01526 | 0.01995 | 2.359 | 7.062 | 1.009 | 1.867 | 1.241 | 3.175 | 0.69 | 4.419 | 1.189 |
| stoichiometry + space group | eDOS | 1600 | 1596 | 1.103 | 0.6822 | 1.172 | 0.5413 | 0.07485 | 0.4556 | 0.0254 | 0.5725 | 0.9637 | 0.4587 | 0.5771 | 1.045 | 5.654 | 5.028 | 5.502 | 0.0176 | 0.01913 | 0.02898 | 0.01043 | 0.01075 | 0.012 | 1.14 | 4.223 | 1.161 | 2.105 | 1.435 | 4.523 | 0.9282 | 3.098 | 1.054 |
| stoichiometry + space group | XRD | 1600 | 1596 | 1.649 | 0.6776 | 1.688 | 0.6112 | 0.08832 | 0.5019 | 0.03136 | 0.6438 | 0.9838 | 0.387 | 0.4469 | 0.8926 | 5.966 | 4.915 | 5.003 | 0.01592 | 0.01557 | 0.03096 | 0.01208 | 0.01089 | 0.01067 | 0.8633 | 8.649 | 1.139 | 2.08 | 1.388 | 3.783 | 0.9607 | 3.145 | 1.036 |
| stoichiometry + space group | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | NQR | 1097 | 1095 | 1.373 | 0.8137 | 1.427 | 0.3683 | 0.08238 | 0.3045 | 0.02996 | 0.3054 | 0.99 | 0.4938 | 0.7524 | 1.371 | 11.32 | 9.85 | 12.99 | 0.02355 | 0.03152 | 0.04896 | 0.02164 | 0.01812 | 0.0289 | 1.103 | 6.035 | 1.009 | 1.894 | 1.19 | 2.311 | 0.8969 | 3.447 | 1.104 |
| stoichiometry + signal | IR | 481 | 481 | 1.155 | 0.9279 | 1.262 | 0.2162 | 0.1229 | 0.1622 | 0.03464 | 0.2391 | 0.9688 | 0.5991 | 0.9237 | 2.119 | 11.33 | 9.721 | 17.03 | 0.0214 | 0.03032 | 0.06918 | 0.02006 | 0.01806 | 0.04374 | 1.401 | 4.815 | 1.209 | 2.106 | 1.457 | 3.115 | 0.7606 | 4.181 | 1.092 |
| stoichiometry + signal | Raman | 508 | 508 | 1.209 | 1.032 | 1.34 | 0.124 | 0.1303 | 0.09646 | 0.04951 | 0.1437 | 0.8701 | 0.7331 | 1.173 | 2.955 | 14.16 | 13.64 | 16.37 | 0.01842 | 0.02446 | 0.1128 | 0.0281 | 0.02608 | 0.03581 | 1.59 | 5.819 | 1.194 | 2.161 | 1.563 | 5.79 | 0.7195 | 3.826 | 1.084 |
| stoichiometry + signal | INS | 1425 | 1421 | 0.8574 | 0.6553 | 0.9371 | 0.4519 | 0.04326 | 0.4098 | 0.01613 | 0.3951 | 0.9775 | 0.4047 | 0.5442 | 1.13 | 10.56 | 10.12 | 11.79 | 0.01376 | 0.0189 | 0.04923 | 0.02317 | 0.02282 | 0.02957 | 0.7948 | 3.124 | 0.9013 | 1.685 | 1.051 | 2.232 | 0.8553 | 2.96 | 1.026 |
| stoichiometry + signal | UV-Vis | 707 | 706 | 1.324 | 1.021 | 1.423 | 0.1839 | 0.1296 | 0.1358 | 0.03219 | 0.1825 | 0.9547 | 0.7861 | 1.007 | 2.439 | 14.67 | 14.14 | 20.08 | 0.03345 | 0.02912 | 0.1023 | 0.0307 | 0.02753 | 0.04663 | 1.765 | 5.786 | 1.133 | 2.079 | 1.423 | 4.199 | 0.7742 | 4.021 | 1.122 |
| stoichiometry + signal | eDOS | 1600 | 1593 | 1.153 | 0.7327 | 1.226 | 0.3175 | 0.06052 | 0.2762 | 0.0203 | 0.3156 | 0.9587 | 0.6204 | 0.8086 | 1.599 | 11.97 | 9.954 | 12.68 | 0.02607 | 0.03254 | 0.06668 | 0.02592 | 0.02071 | 0.03045 | 0.8682 | 4.119 | 1.152 | 2.107 | 1.393 | 3.887 | 0.8629 | 3.335 | 1.066 |
| stoichiometry + signal | XRD | 1600 | 1593 | 0.8419 | 0.6 | 0.9268 | 0.4506 | 0.0677 | 0.3887 | 0.02455 | 0.4263 | 0.9812 | 0.387 | 0.4399 | 0.8771 | 8.199 | 6.87 | 8.749 | 0.01402 | 0.01526 | 0.03215 | 0.01542 | 0.01377 | 0.01978 | 0.784 | 2.75 | 1.116 | 2.043 | 1.345 | 3.491 | 0.9294 | 2.747 | 0.8119 |
| stoichiometry + signal | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | NQR | 1097 | 1096 | 1.303 | 0.7032 | 1.347 | 0.6828 | 0.07925 | 0.5697 | 0.03022 | 0.6445 | 0.9891 | 0.3599 | 0.4002 | 0.7618 | 6.314 | 5.46 | 4.431 | 0.01763 | 0.01326 | 0.02153 | 0.01266 | 0.01101 | 0.008885 | 0.8222 | 5.9 | 0.9487 | 1.775 | 1.14 | 2.452 | 0.9642 | 2.731 | 0.9673 |
| stoichiometry + signal + space group | IR | 481 | 481 | 1.156 | 0.9236 | 1.255 | 0.2765 | 0.1437 | 0.1954 | 0.03041 | 0.3035 | 0.9335 | 0.5333 | 0.7838 | 1.804 | 7.781 | 6.537 | 9.673 | 0.01692 | 0.02375 | 0.05686 | 0.01308 | 0.01138 | 0.02057 | 1.312 | 5.355 | 1.387 | 2.37 | 1.733 | 3.881 | 0.815 | 4.024 | 1.104 |
| stoichiometry + signal + space group | Raman | 508 | 504 | 1.177 | 1.018 | 1.324 | 0.1673 | 0.1402 | 0.1201 | 0.04908 | 0.2677 | 0.878 | 0.705 | 0.9027 | 1.872 | 7.616 | 6.566 | 8.932 | 0.01925 | 0.01807 | 0.05451 | 0.01364 | 0.01254 | 0.01808 | 1.178 | 5.74 | 1.553 | 2.742 | 2.071 | 9.144 | 0.8374 | 4.132 | 1.095 |
| stoichiometry + signal + space group | INS | 1425 | 1422 | 0.7233 | 0.5208 | 0.7967 | 0.6688 | 0.0581 | 0.586 | 0.01888 | 0.6414 | 0.9607 | 0.3052 | 0.3232 | 0.7183 | 5.43 | 5.272 | 4.69 | 0.01005 | 0.008133 | 0.02334 | 0.01103 | 0.0125 | 0.01002 | 0.8451 | 2.562 | 0.9036 | 1.654 | 1.109 | 3.171 | 0.9508 | 2.558 | 0.9561 |
| stoichiometry + signal + space group | UV-Vis | 707 | 705 | 1.167 | 0.8878 | 1.271 | 0.3607 | 0.1182 | 0.2673 | 0.03016 | 0.3932 | 0.9604 | 0.5794 | 0.748 | 1.48 | 7.88 | 6.991 | 7.835 | 0.01912 | 0.01813 | 0.04295 | 0.01406 | 0.01316 | 0.0143 | 1.063 | 5.458 | 1.214 | 2.184 | 1.557 | 5.173 | 0.8551 | 3.38 | 1.102 |
| stoichiometry + signal + space group | eDOS | 1600 | 1593 | 0.9948 | 0.6381 | 1.065 | 0.555 | 0.07158 | 0.4725 | 0.02371 | 0.6044 | 0.9613 | 0.4054 | 0.49 | 0.9491 | 5.95 | 5.428 | 5.641 | 0.01338 | 0.01478 | 0.02692 | 0.01203 | 0.01223 | 0.01293 | 0.8421 | 3.907 | 1.205 | 2.161 | 1.504 | 5.026 | 0.9507 | 2.968 | 0.9965 |
| stoichiometry + signal + space group | XRD | 1600 | 1594 | 0.7456 | 0.5117 | 0.8236 | 0.6375 | 0.08691 | 0.5344 | 0.0305 | 0.6412 | 0.9794 | 0.2818 | 0.3125 | 0.5567 | 5.321 | 4.726 | 4.539 | 0.009509 | 0.008921 | 0.01696 | 0.01141 | 0.01069 | 0.009516 | 0.6599 | 2.401 | 1.086 | 1.977 | 1.334 | 3.758 | 0.9664 | 2.472 | 0.7651 |
| stoichiometry + signal + space group | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |

### EXP1 metrics: Qwen3-8B-unsloth-bnb-4bit

| information configuration | modality | counts.n_test | counts.by_status.scored | ccRMSD.value | ccRMSD.mean | PDD.root_mean_square | RMSE.AtomGen.match_rate_test_set | RMSE.AtomGen.mean_cartesian_rms_angstrom | RMSE.strict.match_rate_test_set | RMSE.strict.mean_cartesian_rms_angstrom | space_group.match_rate_test_set | composition.match_rate_test_set | MAE.average_mae.a | MAE.average_mae.b | MAE.average_mae.c | MAE.average_mae.alpha | MAE.average_mae.beta | MAE.average_mae.gamma | KLD.a | KLD.b | KLD.c | KLD.alpha | KLD.beta | KLD.gamma | density.mean | volume_per_atom.mean | aligned.aligned_rmse.mean | aligned.chamfer.mean | aligned.hausdorff.mean | aligned.sinkhorn.mean | aligned.matched_fraction.mean | XRD.wasserstein.mean | XRD.rwp.mean |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| stoichiometry | NQR | 1097 | 1096 | 1.416 | 0.7542 | 1.462 | 0.4075 | 0.07666 | 0.3464 | 0.03027 | 0.3546 | 0.9891 | 0.4593 | 0.6463 | 1.349 | 11.37 | 9.572 | 11.64 | 0.02372 | 0.02848 | 0.05205 | 0.02252 | 0.01774 | 0.02702 | 0.8265 | 5.969 | 0.9553 | 1.794 | 1.127 | 2.197 | 0.9043 | 3.13 | 1.034 |
| stoichiometry | IR | 481 | 480 | 1.132 | 0.8535 | 1.216 | 0.2474 | 0.1132 | 0.1892 | 0.02961 | 0.2848 | 0.9605 | 0.498 | 0.6525 | 1.945 | 12.29 | 10.71 | 17.09 | 0.01701 | 0.02097 | 0.06541 | 0.02495 | 0.02074 | 0.04489 | 0.9688 | 5.378 | 1.365 | 2.347 | 1.66 | 3.927 | 0.8138 | 3.742 | 1.031 |
| stoichiometry | Raman | 508 | 470 | 1.312 | 1.156 | 1.461 | 0.08071 | 0.1579 | 0.05709 | 0.05738 | 0.06693 | 0.8346 | 0.9707 | 1.548 | 3.27 | 17.71 | 16.49 | 20.94 | 0.03146 | 0.0394 | 0.07978 | 0.03177 | 0.02773 | 0.04788 | 1.691 | 6.024 | 0.9495 | 1.739 | 1.18 | 3.631 | 0.5825 | 4.011 | 1.11 |
| stoichiometry | INS | 1425 | 1425 | 0.8476 | 0.6799 | 0.9319 | 0.3937 | 0.06328 | 0.3396 | 0.01902 | 0.3523 | 0.9846 | 0.5023 | 0.6655 | 1.299 | 11.06 | 10.2 | 12.74 | 0.01993 | 0.02588 | 0.05457 | 0.02399 | 0.02227 | 0.03229 | 0.958 | 3.044 | 0.9571 | 1.789 | 1.12 | 2.453 | 0.8557 | 3.341 | 1.065 |
| stoichiometry | UV-Vis | 707 | 705 | 1.248 | 0.7931 | 1.332 | 0.2447 | 0.09685 | 0.198 | 0.02733 | 0.2291 | 0.9364 | 0.7205 | 0.9133 | 1.955 | 13.87 | 13.25 | 16.2 | 0.02809 | 0.02874 | 0.08251 | 0.02835 | 0.02694 | 0.04121 | 0.8234 | 5.137 | 1.209 | 2.199 | 1.534 | 4.687 | 0.808 | 3.254 | 1.038 |
| stoichiometry | eDOS | 1600 | 1589 | 1.185 | 0.7873 | 1.265 | 0.3019 | 0.05078 | 0.2681 | 0.01974 | 0.2944 | 0.975 | 0.6294 | 0.8035 | 1.654 | 11.7 | 9.654 | 13.24 | 0.02535 | 0.02972 | 0.07665 | 0.02565 | 0.02058 | 0.0318 | 0.9202 | 4.404 | 1.122 | 2.06 | 1.337 | 3.462 | 0.8375 | 3.41 | 1.071 |
| stoichiometry | XRD | 1600 | 1596 | 2.501 | 0.8146 | 2.53 | 0.3456 | 0.06542 | 0.3013 | 0.02277 | 0.3162 | 0.985 | 0.6058 | 0.7616 | 1.449 | 11.87 | 9.276 | 11.84 | 0.02955 | 0.03479 | 0.05614 | 0.0247 | 0.0196 | 0.02799 | 0.8643 | 18.73 | 1.114 | 2.052 | 1.324 | 3.129 | 0.8821 | 3.322 | 1.05 |
| stoichiometry | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | NQR | 1097 | 1097 | 1.498 | 0.9501 | 1.547 | 0.567 | 0.1011 | 0.4394 | 0.04303 | 0.5761 | 0.99 | 0.5065 | 0.6405 | 1.153 | 6.909 | 6.063 | 5.165 | 0.02641 | 0.02145 | 0.03063 | 0.01238 | 0.01099 | 0.009768 | 1.771 | 7.234 | 0.9965 | 1.862 | 1.178 | 2.403 | 0.9344 | 3.698 | 1.132 |
| stoichiometry + space group | IR | 481 | 480 | 1.032 | 0.7782 | 1.125 | 0.3721 | 0.1316 | 0.2765 | 0.03544 | 0.4823 | 0.9647 | 0.427 | 0.5728 | 1.5 | 6.496 | 6.495 | 8.129 | 0.01348 | 0.01412 | 0.04124 | 0.01041 | 0.012 | 0.01774 | 1.06 | 4.597 | 1.347 | 2.284 | 1.665 | 4.083 | 0.8522 | 3.452 | 1.038 |
| stoichiometry + space group | Raman | 508 | 508 | 1.045 | 0.888 | 1.176 | 0.2402 | 0.147 | 0.1654 | 0.0462 | 0.3799 | 0.8839 | 0.5476 | 0.7988 | 1.695 | 7.05 | 6.471 | 8.43 | 0.01253 | 0.01574 | 0.05388 | 0.01274 | 0.01205 | 0.01535 | 1.111 | 4.296 | 1.519 | 2.677 | 2.036 | 9.47 | 0.8695 | 3.609 | 1.039 |
| stoichiometry + space group | INS | 1425 | 1425 | 0.7696 | 0.5474 | 0.8414 | 0.6667 | 0.06174 | 0.5853 | 0.01982 | 0.6407 | 0.9832 | 0.3253 | 0.3657 | 0.7179 | 5.476 | 5.351 | 4.697 | 0.009058 | 0.01002 | 0.02204 | 0.01153 | 0.01267 | 0.01021 | 0.7342 | 2.989 | 0.9184 | 1.691 | 1.116 | 2.945 | 0.9372 | 2.601 | 0.986 |
| stoichiometry + space group | UV-Vis | 707 | 702 | 1.056 | 0.7409 | 1.143 | 0.4314 | 0.1092 | 0.3366 | 0.02999 | 0.4851 | 0.9293 | 0.5291 | 0.6232 | 1.127 | 7.008 | 6.185 | 6.56 | 0.01676 | 0.01583 | 0.02722 | 0.0137 | 0.01255 | 0.01317 | 0.9056 | 4.472 | 1.588 | 2.815 | 2.014 | 7.644 | 0.943 | 3.207 | 1.025 |
| stoichiometry + space group | eDOS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | XRD | 1600 | 1597 | 1.669 | 0.748 | 1.711 | 0.5319 | 0.08449 | 0.4288 | 0.02943 | 0.5713 | 0.9756 | 0.4314 | 0.5481 | 1.09 | 6.62 | 5.801 | 5.758 | 0.01771 | 0.01965 | 0.03717 | 0.01365 | 0.01295 | 0.01173 | 1.05 | 9.022 | 1.128 | 2.069 | 1.366 | 3.5 | 0.9202 | 3.396 | 1.091 |
| stoichiometry + space group | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | NQR | 1097 | 1096 | 1.459 | 0.7324 | 1.5 | 0.4485 | 0.07004 | 0.3792 | 0.0265 | 0.3874 | 0.9881 | 0.4792 | 0.6399 | 1.204 | 10.58 | 9.01 | 10.17 | 0.02639 | 0.02862 | 0.041 | 0.02118 | 0.01686 | 0.02307 | 0.8414 | 5.883 | 0.9397 | 1.767 | 1.104 | 2.245 | 0.9176 | 3.02 | 0.985 |
| stoichiometry + signal | IR | 481 | 477 | 0.9963 | 0.7943 | 1.09 | 0.2391 | 0.1046 | 0.1809 | 0.02253 | 0.2744 | 0.9543 | 0.4869 | 0.6991 | 1.855 | 10.59 | 8.905 | 14.6 | 0.01588 | 0.02332 | 0.06148 | 0.01874 | 0.01726 | 0.03546 | 0.9971 | 4.381 | 1.35 | 2.341 | 1.661 | 3.867 | 0.8246 | 3.681 | 1.056 |
| stoichiometry + signal | Raman | 508 | 504 | 1.298 | 1.122 | 1.432 | 0.1161 | 0.1267 | 0.09449 | 0.05815 | 0.1122 | 0.8287 | 0.8591 | 1.321 | 3.042 | 14.95 | 13.38 | 17.79 | 0.02625 | 0.0307 | 0.09463 | 0.03175 | 0.02682 | 0.04312 | 2.129 | 5.6 | 1.307 | 2.337 | 1.72 | 6.783 | 0.7437 | 4.034 | 1.108 |
| stoichiometry + signal | INS | 1425 | 1420 | 0.7712 | 0.6101 | 0.8504 | 0.4709 | 0.05404 | 0.4182 | 0.01759 | 0.4175 | 0.9867 | 0.4234 | 0.5427 | 1.16 | 10.81 | 10.02 | 11.19 | 0.01491 | 0.01841 | 0.05189 | 0.02373 | 0.02247 | 0.02874 | 0.8508 | 2.735 | 0.9471 | 1.771 | 1.12 | 2.554 | 0.8814 | 2.994 | 1.035 |
| stoichiometry + signal | UV-Vis | 707 | 705 | 1.243 | 0.9393 | 1.333 | 0.2037 | 0.09506 | 0.1669 | 0.03243 | 0.1839 | 0.983 | 0.7662 | 1.161 | 2.453 | 13.81 | 12.78 | 16.46 | 0.02689 | 0.03073 | 0.1024 | 0.0277 | 0.02578 | 0.03891 | 1.205 | 5.592 | 1.02 | 1.871 | 1.25 | 3.302 | 0.7108 | 3.97 | 1.137 |
| stoichiometry + signal | eDOS | 1600 | 1599 | 1.281 | 0.894 | 1.366 | 0.2737 | 0.06478 | 0.2313 | 0.01813 | 0.2637 | 0.9756 | 0.6768 | 0.9378 | 2.031 | 13.76 | 12.62 | 14.27 | 0.02569 | 0.03167 | 0.07691 | 0.02984 | 0.02776 | 0.0349 | 1.393 | 5.028 | 1.078 | 1.996 | 1.272 | 3.092 | 0.7941 | 4.017 | 1.133 |
| stoichiometry + signal | XRD | 1600 | 1599 | 1.445 | 0.6816 | 1.494 | 0.4031 | 0.0758 | 0.3494 | 0.02877 | 0.3969 | 0.9794 | 0.465 | 0.5738 | 1.05 | 10.15 | 8.78 | 9.679 | 0.01904 | 0.02229 | 0.03494 | 0.02103 | 0.01887 | 0.02237 | 1.032 | 7.951 | 1.06 | 1.952 | 1.263 | 3.063 | 0.8759 | 2.986 | 0.9299 |
| stoichiometry + signal | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | NQR | 1097 | 1097 | 1.731 | 1.072 | 1.779 | 0.3947 | 0.1159 | 0.2871 | 0.03985 | 0.3911 | 0.9225 | 0.6367 | 0.7777 | 1.366 | 9.281 | 7.764 | 6.785 | 0.03515 | 0.02908 | 0.04173 | 0.01666 | 0.01428 | 0.0126 | 1.704 | 8.534 | 0.9332 | 1.762 | 1.089 | 1.927 | 0.8358 | 4.079 | 1.16 |
| stoichiometry + signal + space group | IR | 481 | 481 | 1.141 | 0.8769 | 1.245 | 0.3472 | 0.1298 | 0.2516 | 0.0325 | 0.4324 | 0.9439 | 0.4454 | 0.5936 | 1.662 | 6.497 | 5.813 | 8.414 | 0.01352 | 0.0168 | 0.04773 | 0.0109 | 0.01073 | 0.01699 | 1.125 | 5.302 | 1.485 | 2.571 | 1.847 | 4.68 | 0.8695 | 3.733 | 1.071 |
| stoichiometry + signal + space group | Raman | 508 | 503 | 1.276 | 1.092 | 1.411 | 0.1516 | 0.1451 | 0.1102 | 0.05519 | 0.2421 | 0.7835 | 0.7095 | 0.9253 | 1.961 | 7.84 | 7.036 | 10.16 | 0.01901 | 0.01838 | 0.05348 | 0.01287 | 0.01168 | 0.01735 | 1.347 | 6.562 | 1.45 | 2.579 | 1.924 | 8.209 | 0.803 | 4.116 | 1.123 |
| stoichiometry + signal + space group | INS | 1425 | 1425 | 0.7584 | 0.5568 | 0.8347 | 0.6674 | 0.06071 | 0.5818 | 0.01937 | 0.6568 | 0.9747 | 0.283 | 0.3634 | 0.7072 | 5.584 | 5.058 | 4.679 | 0.007368 | 0.01002 | 0.02172 | 0.01118 | 0.01132 | 0.01033 | 0.7991 | 2.782 | 0.9298 | 1.711 | 1.134 | 3.031 | 0.9392 | 2.593 | 0.9768 |
| stoichiometry + signal + space group | UV-Vis | 707 | 704 | 1.13 | 0.7612 | 1.209 | 0.4088 | 0.1219 | 0.3112 | 0.03201 | 0.4979 | 0.9646 | 0.5223 | 0.6986 | 1.244 | 7.729 | 7.199 | 7.55 | 0.01812 | 0.02134 | 0.03132 | 0.01435 | 0.01408 | 0.01489 | 0.9281 | 4.632 | 1.312 | 2.358 | 1.677 | 5.976 | 0.9046 | 3.261 | 1.049 |
| stoichiometry + signal + space group | eDOS | 1600 | 1599 | 1.262 | 0.8032 | 1.324 | 0.4825 | 0.07482 | 0.405 | 0.0257 | 0.54 | 0.8906 | 0.5664 | 0.6455 | 1.426 | 6.432 | 5.552 | 6.18 | 0.02918 | 0.02162 | 0.05236 | 0.01282 | 0.01144 | 0.0128 | 1.579 | 4.912 | 1.128 | 2.069 | 1.355 | 3.665 | 0.8739 | 3.577 | 1.092 |
| stoichiometry + signal + space group | XRD | 1600 | 1600 | 1.512 | 0.5935 | 1.555 | 0.6106 | 0.08696 | 0.5 | 0.02857 | 0.6262 | 0.9819 | 0.3315 | 0.415 | 0.7326 | 5.436 | 4.961 | 4.379 | 0.01351 | 0.01547 | 0.02657 | 0.01115 | 0.01123 | 0.00914 | 0.8172 | 7.702 | 1.087 | 1.989 | 1.313 | 3.467 | 0.9406 | 2.705 | 0.8652 |
| stoichiometry + signal + space group | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |

### EXP1 metrics: Qwen3-14B-unsloth-bnb-4bit

| information configuration | modality | counts.n_test | counts.by_status.scored | ccRMSD.value | ccRMSD.mean | PDD.root_mean_square | RMSE.AtomGen.match_rate_test_set | RMSE.AtomGen.mean_cartesian_rms_angstrom | RMSE.strict.match_rate_test_set | RMSE.strict.mean_cartesian_rms_angstrom | space_group.match_rate_test_set | composition.match_rate_test_set | MAE.average_mae.a | MAE.average_mae.b | MAE.average_mae.c | MAE.average_mae.alpha | MAE.average_mae.beta | MAE.average_mae.gamma | KLD.a | KLD.b | KLD.c | KLD.alpha | KLD.beta | KLD.gamma | density.mean | volume_per_atom.mean | aligned.aligned_rmse.mean | aligned.chamfer.mean | aligned.hausdorff.mean | aligned.sinkhorn.mean | aligned.matched_fraction.mean | XRD.wasserstein.mean | XRD.rwp.mean |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| stoichiometry | NQR | 1097 | 1097 | 1.556 | 0.9177 | 1.602 | 0.3291 | 0.08981 | 0.2653 | 0.03707 | 0.2871 | 0.9854 | 0.5404 | 0.8155 | 1.509 | 11.55 | 9.53 | 13.11 | 0.02785 | 0.0328 | 0.05616 | 0.02148 | 0.0171 | 0.03106 | 1.157 | 7.031 | 0.9527 | 1.794 | 1.103 | 2.035 | 0.8528 | 3.607 | 1.114 |
| stoichiometry | IR | 481 | 481 | 1.022 | 0.7786 | 1.107 | 0.264 | 0.1112 | 0.2058 | 0.03445 | 0.2994 | 0.9709 | 0.4864 | 0.7201 | 2.022 | 13.3 | 11.79 | 16.6 | 0.01613 | 0.02119 | 0.06811 | 0.02846 | 0.0243 | 0.04446 | 1.105 | 4.271 | 1.259 | 2.159 | 1.533 | 3.492 | 0.7993 | 3.649 | 1.035 |
| stoichiometry | Raman | 508 | 507 | 0.9873 | 0.8421 | 1.121 | 0.1732 | 0.1146 | 0.1358 | 0.03201 | 0.1791 | 0.8976 | 0.6308 | 1.048 | 2.327 | 12.89 | 11.7 | 14.48 | 0.01905 | 0.02828 | 0.07805 | 0.02603 | 0.02255 | 0.03406 | 1.2 | 4.068 | 1.348 | 2.398 | 1.787 | 7.657 | 0.7906 | 3.507 | 1.028 |
| stoichiometry | INS | 1425 | 1424 | 0.7307 | 0.5566 | 0.8082 | 0.4723 | 0.04448 | 0.4211 | 0.01529 | 0.4056 | 0.993 | 0.4296 | 0.5855 | 1.159 | 11.55 | 10.82 | 11.92 | 0.01599 | 0.02278 | 0.05294 | 0.02656 | 0.02443 | 0.03099 | 0.673 | 2.345 | 0.9101 | 1.697 | 1.074 | 2.493 | 0.8742 | 2.802 | 0.9905 |
| stoichiometry | UV-Vis | 707 | 706 | 1.153 | 0.786 | 1.25 | 0.2504 | 0.1015 | 0.2037 | 0.03611 | 0.2235 | 0.9646 | 0.7027 | 0.8532 | 1.836 | 11.69 | 10.94 | 13.69 | 0.02655 | 0.02653 | 0.06108 | 0.02337 | 0.02084 | 0.03194 | 0.9555 | 4.488 | 1.194 | 2.177 | 1.515 | 4.944 | 0.8326 | 3.307 | 1.042 |
| stoichiometry | eDOS | 1600 | 1600 | 1.165 | 0.771 | 1.248 | 0.3156 | 0.06242 | 0.2787 | 0.02406 | 0.3056 | 0.9838 | 0.6457 | 0.8539 | 1.809 | 12.72 | 10.81 | 14.48 | 0.02447 | 0.02958 | 0.06474 | 0.02929 | 0.02413 | 0.03719 | 1.027 | 4.158 | 1.111 | 2.048 | 1.321 | 3.334 | 0.8203 | 3.495 | 1.103 |
| stoichiometry | XRD | 1600 | 1600 | 2.934 | 0.8714 | 2.96 | 0.3594 | 0.06408 | 0.3137 | 0.02534 | 0.34 | 0.9912 | 0.6003 | 0.8297 | 1.439 | 12.28 | 9.742 | 12.8 | 0.03015 | 0.03959 | 0.05556 | 0.02738 | 0.02123 | 0.03095 | 0.9354 | 25.21 | 1.081 | 1.998 | 1.284 | 2.9 | 0.8549 | 3.364 | 1.064 |
| stoichiometry | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | NQR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | IR | 481 | 479 | 1.05 | 0.7225 | 1.127 | 0.422 | 0.09079 | 0.3347 | 0.02426 | 0.5156 | 0.948 | 0.3899 | 0.4253 | 1.215 | 5.604 | 5.007 | 6.362 | 0.0147 | 0.01221 | 0.02914 | 0.01042 | 0.009431 | 0.01579 | 1.38 | 4.475 | 1.504 | 2.547 | 1.879 | 5.404 | 0.9435 | 3.32 | 0.9593 |
| stoichiometry + space group | Raman | 508 | 508 | 1.013 | 0.8471 | 1.141 | 0.2776 | 0.1797 | 0.1693 | 0.04938 | 0.4094 | 0.8996 | 0.5772 | 0.7722 | 1.92 | 6.525 | 5.633 | 7.348 | 0.01444 | 0.01533 | 0.08417 | 0.01122 | 0.01046 | 0.01453 | 1.096 | 4.308 | 1.56 | 2.766 | 2.072 | 9.562 | 0.8905 | 3.484 | 1.038 |
| stoichiometry + space group | INS | 1425 | 1423 | 0.6923 | 0.4646 | 0.7575 | 0.7165 | 0.05523 | 0.6428 | 0.01973 | 0.6884 | 0.9796 | 0.2525 | 0.2939 | 0.6913 | 4.626 | 4.554 | 4.469 | 0.006512 | 0.007709 | 0.02896 | 0.009451 | 0.01103 | 0.01078 | 0.6765 | 2.351 | 0.9049 | 1.656 | 1.118 | 3.325 | 0.9738 | 2.325 | 0.9126 |
| stoichiometry + space group | UV-Vis | 707 | 707 | 0.9733 | 0.6959 | 1.066 | 0.4597 | 0.1249 | 0.3366 | 0.03254 | 0.4979 | 0.9491 | 0.4504 | 0.5608 | 1.146 | 6.124 | 5.408 | 5.979 | 0.01382 | 0.01528 | 0.04737 | 0.01074 | 0.01012 | 0.01115 | 0.8501 | 3.906 | 1.338 | 2.397 | 1.719 | 6.369 | 0.9348 | 3.001 | 1.006 |
| stoichiometry + space group | eDOS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | XRD | 1600 | 1594 | 1.618 | 0.7224 | 1.656 | 0.5775 | 0.09272 | 0.4619 | 0.03059 | 0.6012 | 0.975 | 0.4214 | 0.4841 | 1.046 | 6.102 | 5.019 | 5.432 | 0.01697 | 0.0164 | 0.03443 | 0.01222 | 0.01131 | 0.01159 | 1.119 | 8.784 | 1.124 | 2.046 | 1.374 | 3.66 | 0.9447 | 3.227 | 1.071 |
| stoichiometry + space group | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | NQR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | IR | 481 | 481 | 1.172 | 0.8397 | 1.265 | 0.2765 | 0.1149 | 0.2058 | 0.02299 | 0.2973 | 0.9709 | 0.5052 | 0.6859 | 1.999 | 11.51 | 10.42 | 15.81 | 0.01755 | 0.02114 | 0.06888 | 0.02244 | 0.02051 | 0.03943 | 1.049 | 5.027 | 1.276 | 2.211 | 1.588 | 3.742 | 0.8153 | 3.643 | 1.058 |
| stoichiometry + signal | Raman | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | INS | 1425 | 1425 | 0.7263 | 0.5514 | 0.8061 | 0.52 | 0.0573 | 0.4519 | 0.01637 | 0.4386 | 0.9923 | 0.3828 | 0.5067 | 1.066 | 9.758 | 9.046 | 10.66 | 0.01347 | 0.01877 | 0.04344 | 0.02135 | 0.02073 | 0.02681 | 0.7122 | 2.471 | 0.9153 | 1.709 | 1.08 | 2.425 | 0.8788 | 2.743 | 0.9895 |
| stoichiometry + signal | UV-Vis | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | eDOS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | XRD | 1600 | 1590 | 1.44 | 0.5733 | 1.487 | 0.5019 | 0.07025 | 0.435 | 0.02419 | 0.465 | 0.9675 | 0.3636 | 0.447 | 0.7486 | 7.607 | 6.675 | 8.109 | 0.01555 | 0.01789 | 0.02419 | 0.01502 | 0.01336 | 0.01875 | 0.7066 | 7.445 | 1.11 | 2.02 | 1.355 | 3.56 | 0.9414 | 2.595 | 0.7976 |
| stoichiometry + signal | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | NQR | 1097 | 1097 | 1.503 | 0.8208 | 1.541 | 0.5943 | 0.08797 | 0.4795 | 0.03832 | 0.5816 | 0.9918 | 0.4318 | 0.5147 | 0.9855 | 6.948 | 5.796 | 5.515 | 0.02528 | 0.0197 | 0.02818 | 0.01281 | 0.011 | 0.01061 | 1.187 | 6.836 | 0.9533 | 1.784 | 1.144 | 2.373 | 0.9412 | 3.222 | 1.076 |
| stoichiometry + signal + space group | IR | 481 | 481 | 1.157 | 0.8932 | 1.245 | 0.3493 | 0.1494 | 0.237 | 0.03037 | 0.4116 | 0.9272 | 0.4875 | 0.6525 | 1.719 | 7.989 | 6.797 | 9.442 | 0.01743 | 0.0175 | 0.04195 | 0.01442 | 0.01305 | 0.01984 | 1.469 | 5.296 | 1.419 | 2.47 | 1.752 | 4.394 | 0.8625 | 3.86 | 1.059 |
| stoichiometry + signal + space group | Raman | 508 | 506 | 1.006 | 0.8439 | 1.12 | 0.2815 | 0.1439 | 0.2028 | 0.04285 | 0.439 | 0.9055 | 0.5367 | 0.7835 | 1.665 | 6.228 | 5.684 | 6.857 | 0.013 | 0.01553 | 0.05573 | 0.01126 | 0.01075 | 0.01359 | 1.271 | 4.159 | 1.589 | 2.791 | 2.126 | 10.58 | 0.927 | 3.471 | 1.035 |
| stoichiometry + signal + space group | INS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | UV-Vis | 707 | 706 | 1.222 | 0.7469 | 1.293 | 0.4413 | 0.1075 | 0.3451 | 0.02961 | 0.5092 | 0.9533 | 0.4888 | 0.6265 | 1.095 | 6.946 | 6.854 | 6.39 | 0.01527 | 0.02129 | 0.03032 | 0.01337 | 0.01362 | 0.01235 | 0.8845 | 5.352 | 1.318 | 2.38 | 1.69 | 6.137 | 0.9303 | 3.09 | 1.002 |
| stoichiometry + signal + space group | XRD | 1600 | 1592 | 1.493 | 0.6028 | 1.538 | 0.595 | 0.07796 | 0.5062 | 0.02949 | 0.6088 | 0.9769 | 0.3162 | 0.3812 | 0.6272 | 5.433 | 4.913 | 5.109 | 0.01292 | 0.01589 | 0.02231 | 0.011 | 0.01125 | 0.01045 | 0.7893 | 7.636 | 1.089 | 1.985 | 1.334 | 3.599 | 0.9448 | 2.63 | 0.8186 |
| stoichiometry + signal + space group | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |

### EXP1 metrics: gemma-3-270m-it-unsloth-bnb-4bit

| information configuration | modality | counts.n_test | counts.by_status.scored | ccRMSD.value | ccRMSD.mean | PDD.root_mean_square | RMSE.AtomGen.match_rate_test_set | RMSE.AtomGen.mean_cartesian_rms_angstrom | RMSE.strict.match_rate_test_set | RMSE.strict.mean_cartesian_rms_angstrom | space_group.match_rate_test_set | composition.match_rate_test_set | MAE.average_mae.a | MAE.average_mae.b | MAE.average_mae.c | MAE.average_mae.alpha | MAE.average_mae.beta | MAE.average_mae.gamma | KLD.a | KLD.b | KLD.c | KLD.alpha | KLD.beta | KLD.gamma | density.mean | volume_per_atom.mean | aligned.aligned_rmse.mean | aligned.chamfer.mean | aligned.hausdorff.mean | aligned.sinkhorn.mean | aligned.matched_fraction.mean | XRD.wasserstein.mean | XRD.rwp.mean |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| stoichiometry | NQR | 1097 | 1090 | 1.481 | 0.9548 | 1.549 | 0.2799 | 0.09867 | 0.2224 | 0.03827 | 0.2762 | 0.9553 | 0.5945 | 0.8271 | 1.633 | 11.66 | 9.956 | 13.98 | 0.02948 | 0.03347 | 0.06321 | 0.02116 | 0.01731 | 0.03032 | 1.347 | 6.654 | 1.02 | 1.923 | 1.197 | 2.244 | 0.8695 | 3.768 | 1.157 |
| stoichiometry | IR | 481 | 478 | 1.184 | 0.9781 | 1.311 | 0.1767 | 0.1615 | 0.1164 | 0.04514 | 0.21 | 0.8711 | 0.5856 | 0.8395 | 2.09 | 14.37 | 12.99 | 21.46 | 0.01984 | 0.02947 | 0.06284 | 0.03051 | 0.02784 | 0.05892 | 1.189 | 5.285 | 1.3 | 2.247 | 1.566 | 3.378 | 0.7585 | 4.082 | 1.075 |
| stoichiometry | Raman | 508 | 124 | 1.33 | 1.139 | 1.468 | 0.02165 | 0.1735 | 0.01575 | 0.05735 | 0.0315 | 0.1122 | 0.915 | 1.35 | 3.588 | 14.37 | 14.51 | 22.99 | 0.02417 | 0.03194 | 0.1965 | 0.02772 | 0.02739 | 0.06266 | 1.872 | 5.723 | 1.307 | 2.309 | 1.711 | 6.272 | 0.7029 | 3.996 | 1.124 |
| stoichiometry | INS | 1425 | 1420 | 1.077 | 0.8529 | 1.171 | 0.36 | 0.05207 | 0.3067 | 0.01057 | 0.3172 | 0.9354 | 0.5558 | 0.6625 | 1.328 | 13.32 | 12.7 | 15.13 | 0.01923 | 0.02379 | 0.05341 | 0.03111 | 0.02943 | 0.03963 | 1.16 | 4.427 | 1.003 | 1.871 | 1.162 | 2.364 | 0.8273 | 3.598 | 1.121 |
| stoichiometry | UV-Vis | 707 | 626 | 1.619 | 1.268 | 1.734 | 0.1216 | 0.197 | 0.06931 | 0.03954 | 0.08628 | 0.761 | 0.8099 | 1.154 | 3.537 | 17.46 | 17.27 | 21.12 | 0.02904 | 0.03254 | 0.2175 | 0.03773 | 0.03744 | 0.05327 | 1.935 | 8.435 | 1.169 | 2.11 | 1.428 | 3.492 | 0.6791 | 4.524 | 1.166 |
| stoichiometry | eDOS | 1600 | 1591 | 1.322 | 0.9113 | 1.427 | 0.2687 | 0.06169 | 0.2294 | 0.01864 | 0.2631 | 0.9094 | 0.7469 | 0.9308 | 1.928 | 13.49 | 11.7 | 14.06 | 0.03172 | 0.03549 | 0.09876 | 0.03079 | 0.02548 | 0.03521 | 1.245 | 4.945 | 1.098 | 2.019 | 1.301 | 3.126 | 0.8049 | 3.806 | 1.126 |
| stoichiometry | XRD | 1600 | 1594 | 1.742 | 0.9401 | 1.812 | 0.245 | 0.07404 | 0.2025 | 0.02088 | 0.2238 | 0.8969 | 0.6853 | 0.8952 | 1.746 | 14.87 | 12.81 | 15.69 | 0.02909 | 0.03371 | 0.06552 | 0.03325 | 0.02904 | 0.03884 | 1.406 | 9.409 | 1.145 | 2.125 | 1.349 | 2.988 | 0.824 | 4.037 | 1.154 |
| stoichiometry | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | NQR | 1097 | 1093 | 1.936 | 1.064 | 1.991 | 0.5196 | 0.1205 | 0.3792 | 0.03939 | 0.5141 | 0.9581 | 0.5483 | 0.6393 | 1.106 | 7.267 | 6.099 | 6.066 | 0.03177 | 0.02679 | 0.03528 | 0.01352 | 0.01159 | 0.01212 | 1.389 | 9.83 | 1.126 | 2.114 | 1.336 | 2.764 | 0.9432 | 3.791 | 1.137 |
| stoichiometry + space group | IR | 481 | 477 | 1.432 | 1.203 | 1.532 | 0.2183 | 0.1701 | 0.1435 | 0.03849 | 0.262 | 0.7879 | 0.6468 | 0.9197 | 2.349 | 9.382 | 7.789 | 10.05 | 0.0177 | 0.0253 | 0.07692 | 0.01402 | 0.01145 | 0.01814 | 1.859 | 7.136 | 1.177 | 2.022 | 1.42 | 2.907 | 0.7133 | 4.555 | 1.132 |
| stoichiometry + space group | Raman | 508 | 458 | 1.727 | 1.519 | 1.855 | 0.04921 | 0.1923 | 0.0315 | 0.07095 | 0.0689 | 0.3406 | 0.9677 | 1.362 | 3.653 | 14.22 | 16.77 | 18.28 | 0.02796 | 0.03036 | 0.1189 | 0.01857 | 0.01828 | 0.02065 | 2.038 | 8.926 | 1.305 | 2.18 | 1.719 | 5.227 | 0.6194 | 5.205 | 1.124 |
| stoichiometry + space group | INS | 1425 | 1419 | 2.251 | 0.7036 | 2.289 | 0.5916 | 0.07578 | 0.4968 | 0.02007 | 0.5544 | 0.9375 | 0.3928 | 0.4624 | 0.9321 | 5.587 | 5.405 | 5.118 | 0.015 | 0.01653 | 0.039 | 0.01189 | 0.01288 | 0.01136 | 1.002 | 21.55 | 0.9921 | 1.836 | 1.204 | 3.039 | 0.9233 | 3.052 | 1.066 |
| stoichiometry + space group | UV-Vis | 707 | 571 | 1.647 | 1.304 | 1.758 | 0.1711 | 0.1358 | 0.1231 | 0.03702 | 0.2008 | 0.6733 | 0.8944 | 1.017 | 2.242 | 12.4 | 10.73 | 11.3 | 0.03528 | 0.02856 | 0.09808 | 0.02004 | 0.01788 | 0.01879 | 1.773 | 8.271 | 1.136 | 2.072 | 1.401 | 4.03 | 0.7298 | 4.577 | 1.175 |
| stoichiometry + space group | eDOS | 1600 | 1588 | 1.134 | 0.7602 | 1.224 | 0.5188 | 0.07469 | 0.4375 | 0.02518 | 0.5506 | 0.9075 | 0.4801 | 0.5486 | 1.212 | 5.77 | 4.909 | 5.603 | 0.01895 | 0.01628 | 0.05755 | 0.01148 | 0.0104 | 0.01285 | 1.039 | 4.478 | 1.241 | 2.243 | 1.527 | 4.717 | 0.9254 | 3.405 | 1.087 |
| stoichiometry + space group | XRD | 1600 | 1577 | 1.745 | 0.92 | 1.808 | 0.4481 | 0.1034 | 0.3319 | 0.02841 | 0.4756 | 0.8962 | 0.504 | 0.5922 | 1.277 | 7.447 | 5.973 | 7.273 | 0.0185 | 0.01989 | 0.04488 | 0.01553 | 0.014 | 0.01609 | 1.442 | 9.495 | 1.16 | 2.13 | 1.397 | 3.578 | 0.9108 | 3.782 | 1.148 |
| stoichiometry + space group | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | NQR | 1097 | 1091 | 2.27 | 1.586 | 2.337 | 0.1331 | 0.09874 | 0.09754 | 0.02901 | 0.1449 | 0.8304 | 0.8441 | 1.143 | 2.198 | 14.61 | 12.89 | 12.27 | 0.04638 | 0.04709 | 0.0934 | 0.02406 | 0.01993 | 0.02458 | 3.427 | 12.61 | 0.9505 | 1.799 | 1.085 | 1.767 | 0.7794 | 5.053 | 1.229 |
| stoichiometry + signal | IR | 481 | 477 | 1.284 | 1.019 | 1.395 | 0.185 | 0.1939 | 0.1081 | 0.03878 | 0.2079 | 0.8295 | 0.5855 | 0.8725 | 2.084 | 14.4 | 12 | 18 | 0.01911 | 0.03403 | 0.06778 | 0.03041 | 0.02521 | 0.04863 | 1.435 | 6.235 | 1.48 | 2.569 | 1.792 | 3.973 | 0.8 | 4.464 | 1.099 |
| stoichiometry + signal | Raman | 508 | 485 | 4.903 | 1.444 | 4.959 | 0.06299 | 0.2555 | 0.0315 | 0.08227 | 0.04724 | 0.3583 | 1.084 | 1.525 | 2.761 | 14.91 | 13.59 | 21.81 | 0.05265 | 0.05887 | 0.09732 | 0.03151 | 0.02776 | 0.04948 | 1.647 | 122.1 | 1.402 | 2.476 | 1.827 | 6.692 | 0.6998 | 4.442 | 1.115 |
| stoichiometry + signal | INS | 1425 | 1420 | 1.2 | 1.03 | 1.321 | 0.2723 | 0.05971 | 0.2302 | 0.006265 | 0.2547 | 0.8428 | 0.658 | 0.8167 | 1.723 | 12.94 | 11.98 | 16.52 | 0.02335 | 0.02956 | 0.08132 | 0.02861 | 0.02591 | 0.03918 | 1.472 | 5.207 | 1.046 | 1.978 | 1.196 | 2.169 | 0.8 | 4.327 | 1.171 |
| stoichiometry + signal | UV-Vis | 707 | 65 | 1.377 | 1.24 | 1.491 | 0.007072 | 0.3078 | 0.002829 | 0.1448 | 0.007072 | 0.07638 | 0.8783 | 1.546 | 3.278 | 20.47 | 18.16 | 24.83 | 0.02913 | 0.05155 | 0.09523 | 0.04884 | 0.04194 | 0.07203 | 2.621 | 6.259 | 1.118 | 2.073 | 1.332 | 3.135 | 0.6598 | 4.807 | 1.177 |
| stoichiometry + signal | eDOS | 1600 | 1468 | 1.347 | 0.9207 | 1.437 | 0.26 | 0.07123 | 0.2119 | 0.01772 | 0.2444 | 0.825 | 0.7124 | 0.892 | 1.971 | 13.09 | 11.71 | 14.68 | 0.03118 | 0.03244 | 0.1047 | 0.02918 | 0.02521 | 0.03588 | 1.564 | 5.189 | 1.115 | 2.055 | 1.326 | 3.186 | 0.8171 | 3.871 | 1.126 |
| stoichiometry + signal | XRD | 1600 | 1326 | 1.772 | 0.8712 | 1.847 | 0.2775 | 0.07976 | 0.2306 | 0.02682 | 0.2669 | 0.7744 | 0.5072 | 0.656 | 1.173 | 10.63 | 8.782 | 10.92 | 0.02228 | 0.02807 | 0.03799 | 0.02139 | 0.01779 | 0.02505 | 1.206 | 10.19 | 1.122 | 2.07 | 1.337 | 3.11 | 0.8715 | 3.421 | 0.9759 |
| stoichiometry + signal | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | NQR | 1097 | 1093 | 2.264 | 1.487 | 2.319 | 0.2981 | 0.1201 | 0.2215 | 0.04536 | 0.2744 | 0.9015 | 0.8156 | 0.9242 | 1.784 | 11.03 | 9.374 | 8.405 | 0.05249 | 0.04074 | 0.06793 | 0.02117 | 0.01744 | 0.01584 | 2.801 | 13.28 | 0.9681 | 1.829 | 1.115 | 2.033 | 0.8188 | 4.614 | 1.226 |
| stoichiometry + signal + space group | IR | 481 | 472 | 1.302 | 0.9936 | 1.403 | 0.3306 | 0.148 | 0.2328 | 0.03327 | 0.3638 | 0.869 | 0.5117 | 0.5941 | 1.608 | 7.668 | 6.749 | 9.359 | 0.01791 | 0.01963 | 0.05352 | 0.01441 | 0.01331 | 0.02142 | 1.342 | 6.115 | 1.397 | 2.41 | 1.734 | 4.38 | 0.8618 | 4.077 | 1.077 |
| stoichiometry + signal + space group | Raman | 508 | 502 | 1.465 | 1.263 | 1.635 | 0.08661 | 0.2067 | 0.04528 | 0.02946 | 0.1339 | 0.3563 | 0.8586 | 0.9876 | 2.409 | 8.223 | 7.768 | 10.51 | 0.02479 | 0.02275 | 0.08309 | 0.01335 | 0.01183 | 0.01772 | 1.622 | 7.069 | 1.585 | 2.81 | 2.102 | 8.76 | 0.822 | 4.978 | 1.111 |
| stoichiometry + signal + space group | INS | 1425 | 1424 | 1.335 | 1.067 | 1.417 | 0.4028 | 0.06892 | 0.3354 | 0.01472 | 0.3839 | 0.8302 | 0.643 | 0.7823 | 1.431 | 9.072 | 7.318 | 6.629 | 0.0319 | 0.03121 | 0.06279 | 0.01698 | 0.01488 | 0.01431 | 4.522 | 6.071 | 0.8143 | 1.549 | 0.9271 | 1.624 | 0.779 | 4.026 | 1.179 |
| stoichiometry + signal + space group | UV-Vis | 707 | 700 | 1.445 | 0.9882 | 1.539 | 0.3112 | 0.1643 | 0.2065 | 0.04015 | 0.3281 | 0.7779 | 0.6084 | 0.8324 | 1.446 | 7.511 | 6.831 | 7.94 | 0.01917 | 0.02763 | 0.04106 | 0.0137 | 0.01277 | 0.0155 | 1.314 | 7.281 | 1.409 | 2.546 | 1.788 | 5.794 | 0.8744 | 3.905 | 1.106 |
| stoichiometry + signal + space group | eDOS | 1600 | 1565 | 1.424 | 1.039 | 1.529 | 0.3781 | 0.08106 | 0.3019 | 0.02015 | 0.4138 | 0.8581 | 0.643 | 0.7794 | 1.536 | 6.648 | 5.598 | 6.506 | 0.0252 | 0.02469 | 0.06261 | 0.01239 | 0.01176 | 0.01246 | 1.687 | 6.162 | 1.282 | 2.258 | 1.658 | 4.383 | 0.8591 | 4.264 | 1.176 |
| stoichiometry + signal + space group | XRD | 1600 | 1577 | 1.85 | 1.067 | 1.935 | 0.3962 | 0.1213 | 0.2775 | 0.02436 | 0.4069 | 0.8638 | 0.5683 | 0.6216 | 1.079 | 7.473 | 6.691 | 8.382 | 0.02117 | 0.02085 | 0.03448 | 0.01413 | 0.01465 | 0.0156 | 1.446 | 10.29 | 1.22 | 2.215 | 1.479 | 3.605 | 0.8992 | 3.965 | 1.05 |
| stoichiometry + signal + space group | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |

### EXP1 metrics: gemma-3-1b-it-unsloth-bnb-4bit

| information configuration | modality | counts.n_test | counts.by_status.scored | ccRMSD.value | ccRMSD.mean | PDD.root_mean_square | RMSE.AtomGen.match_rate_test_set | RMSE.AtomGen.mean_cartesian_rms_angstrom | RMSE.strict.match_rate_test_set | RMSE.strict.mean_cartesian_rms_angstrom | space_group.match_rate_test_set | composition.match_rate_test_set | MAE.average_mae.a | MAE.average_mae.b | MAE.average_mae.c | MAE.average_mae.alpha | MAE.average_mae.beta | MAE.average_mae.gamma | KLD.a | KLD.b | KLD.c | KLD.alpha | KLD.beta | KLD.gamma | density.mean | volume_per_atom.mean | aligned.aligned_rmse.mean | aligned.chamfer.mean | aligned.hausdorff.mean | aligned.sinkhorn.mean | aligned.matched_fraction.mean | XRD.wasserstein.mean | XRD.rwp.mean |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| stoichiometry | NQR | 1097 | 1094 | 1.642 | 0.9802 | 1.703 | 0.3099 | 0.08921 | 0.2479 | 0.03221 | 0.2735 | 0.9626 | 0.5825 | 0.8057 | 1.409 | 12.27 | 10.49 | 14.35 | 0.03405 | 0.03418 | 0.05228 | 0.02315 | 0.01875 | 0.03379 | 1.324 | 7.237 | 0.9651 | 1.828 | 1.128 | 2.111 | 0.8478 | 3.754 | 1.137 |
| stoichiometry | IR | 481 | 476 | 1.487 | 1.113 | 1.593 | 0.1788 | 0.1515 | 0.1143 | 0.03396 | 0.2183 | 0.7526 | 0.6551 | 0.8968 | 2.849 | 15.08 | 13.8 | 19.42 | 0.02645 | 0.03313 | 0.1142 | 0.03072 | 0.02776 | 0.04985 | 1.296 | 7.519 | 1.333 | 2.35 | 1.624 | 3.282 | 0.7401 | 4.493 | 1.109 |
| stoichiometry | Raman | 508 | 125 | 1.309 | 1.105 | 1.423 | 0.02559 | 0.1388 | 0.01969 | 0.03507 | 0.03937 | 0.128 | 0.8336 | 1.237 | 2.642 | 13.51 | 13.76 | 18.19 | 0.02187 | 0.03014 | 0.1161 | 0.02491 | 0.02501 | 0.0461 | 1.69 | 6.121 | 1.256 | 2.27 | 1.645 | 6.378 | 0.7506 | 3.853 | 1.068 |
| stoichiometry | INS | 1425 | 1424 | 0.8167 | 0.6221 | 0.9014 | 0.4225 | 0.05386 | 0.3712 | 0.0145 | 0.3747 | 0.9453 | 0.4671 | 0.5888 | 1.193 | 11.47 | 10.69 | 12.28 | 0.01912 | 0.02211 | 0.04965 | 0.02531 | 0.02387 | 0.03157 | 0.9148 | 2.634 | 0.9193 | 1.71 | 1.091 | 2.492 | 0.876 | 3.062 | 1.008 |
| stoichiometry | UV-Vis | 707 | 637 | 1.369 | 1.06 | 1.492 | 0.1598 | 0.1281 | 0.1188 | 0.04463 | 0.14 | 0.7129 | 0.7778 | 1.064 | 2.568 | 14.83 | 14.34 | 16.84 | 0.02851 | 0.03128 | 0.1115 | 0.03127 | 0.02946 | 0.04071 | 2.229 | 5.905 | 1.029 | 1.879 | 1.269 | 3.365 | 0.7078 | 4.333 | 1.156 |
| stoichiometry | eDOS | 1600 | 1573 | 1.351 | 0.9756 | 1.436 | 0.22 | 0.05426 | 0.1956 | 0.01463 | 0.2294 | 0.7994 | 0.7643 | 0.9612 | 2.356 | 14.94 | 13.98 | 16.03 | 0.02895 | 0.03356 | 0.1256 | 0.03402 | 0.03138 | 0.04019 | 2.184 | 5.359 | 1.042 | 1.976 | 1.192 | 2.336 | 0.7601 | 4.124 | 1.147 |
| stoichiometry | XRD | 1600 | 1593 | 1.764 | 1.021 | 1.845 | 0.2156 | 0.07051 | 0.1806 | 0.01611 | 0.2037 | 0.8662 | 0.7091 | 0.9926 | 2.075 | 15.06 | 12.74 | 17.19 | 0.02796 | 0.03599 | 0.08511 | 0.0337 | 0.02862 | 0.0425 | 1.535 | 9.843 | 1.169 | 2.194 | 1.363 | 2.672 | 0.8012 | 4.217 | 1.183 |
| stoichiometry | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | NQR | 1097 | 1093 | 18.82 | 1.424 | 18.82 | 0.5962 | 0.09638 | 0.4722 | 0.03968 | 0.5816 | 0.9608 | 0.8511 | 0.9382 | 1.403 | 6.571 | 5.79 | 4.685 | 0.1205 | 0.106 | 0.09263 | 0.01283 | 0.01169 | 0.009271 | 1.293 | 9047 | 1.197 | 2.264 | 1.396 | 3.299 | 0.9449 | 3.393 | 1.087 |
| stoichiometry + space group | IR | 481 | 477 | 1.585 | 1.296 | 1.686 | 0.2141 | 0.1886 | 0.1331 | 0.049 | 0.2786 | 0.7006 | 0.7456 | 0.9877 | 2.171 | 9.269 | 7.399 | 11.67 | 0.02825 | 0.03381 | 0.06963 | 0.01583 | 0.01379 | 0.02167 | 2.339 | 8.486 | 1.278 | 2.276 | 1.555 | 3.021 | 0.745 | 4.817 | 1.151 |
| stoichiometry + space group | Raman | 508 | 497 | 1.588 | 1.303 | 1.712 | 0.1083 | 0.1318 | 0.08268 | 0.04536 | 0.1614 | 0.3917 | 0.8285 | 1.218 | 2.245 | 8.532 | 7.257 | 10.49 | 0.02801 | 0.02956 | 0.05029 | 0.01481 | 0.01246 | 0.01918 | 2.193 | 8.384 | 1.033 | 1.894 | 1.332 | 4.34 | 0.6473 | 4.338 | 1.106 |
| stoichiometry + space group | INS | 1425 | 1423 | 0.8244 | 0.6016 | 0.901 | 0.6512 | 0.065 | 0.5572 | 0.01805 | 0.5853 | 0.9488 | 0.3094 | 0.362 | 0.7548 | 5.354 | 5.548 | 4.649 | 0.008593 | 0.009466 | 0.02658 | 0.01143 | 0.01308 | 0.01021 | 0.8225 | 3.151 | 0.8866 | 1.647 | 1.076 | 2.756 | 0.9281 | 2.72 | 1.008 |
| stoichiometry + space group | UV-Vis | 707 | 578 | 1.316 | 1.036 | 1.424 | 0.2588 | 0.1517 | 0.1782 | 0.03227 | 0.2546 | 0.6549 | 0.6474 | 0.7348 | 1.356 | 7.298 | 6.337 | 6.882 | 0.01958 | 0.01992 | 0.03698 | 0.01297 | 0.01135 | 0.01198 | 1.312 | 6.87 | 1.421 | 2.558 | 1.818 | 6.421 | 0.9046 | 4.015 | 1.112 |
| stoichiometry + space group | eDOS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | XRD | 1600 | 1593 | 4.028 | 0.9011 | 4.049 | 0.5587 | 0.08886 | 0.4419 | 0.02545 | 0.5663 | 0.9581 | 0.4835 | 0.5704 | 1.166 | 5.54 | 4.97 | 5.052 | 0.03141 | 0.03165 | 0.0538 | 0.01092 | 0.01099 | 0.01101 | 1.062 | 98.06 | 1.181 | 2.147 | 1.444 | 3.847 | 0.9342 | 3.314 | 1.067 |
| stoichiometry + space group | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | NQR | 1097 | 1092 | 1.439 | 0.8186 | 1.491 | 0.4239 | 0.0875 | 0.3482 | 0.03018 | 0.3619 | 0.9599 | 0.4659 | 0.6551 | 1.237 | 10.12 | 8.621 | 10.58 | 0.02411 | 0.02904 | 0.04446 | 0.01907 | 0.01597 | 0.02288 | 1.133 | 6.011 | 0.9744 | 1.838 | 1.153 | 2.332 | 0.9148 | 3.361 | 1.049 |
| stoichiometry + signal | IR | 481 | 479 | 1.222 | 0.98 | 1.338 | 0.2183 | 0.1738 | 0.1414 | 0.04344 | 0.2453 | 0.8108 | 0.5629 | 0.7574 | 1.981 | 12.77 | 12.15 | 16.34 | 0.02086 | 0.02515 | 0.06033 | 0.02634 | 0.02445 | 0.04048 | 1.145 | 5.655 | 1.322 | 2.28 | 1.582 | 3.329 | 0.7594 | 4.112 | 1.084 |
| stoichiometry + signal | Raman | 508 | 505 | 1.325 | 1.113 | 1.454 | 0.09842 | 0.1029 | 0.08268 | 0.04351 | 0.09842 | 0.4252 | 0.7767 | 1.225 | 3.037 | 14.81 | 13.92 | 15.95 | 0.02327 | 0.03163 | 0.1347 | 0.02935 | 0.02627 | 0.03738 | 1.595 | 6.45 | 1.126 | 2.041 | 1.449 | 5.2 | 0.6688 | 4.339 | 1.088 |
| stoichiometry + signal | INS | 1425 | 1424 | 15.1 | 1.086 | 15.11 | 0.4435 | 0.04947 | 0.3937 | 0.01816 | 0.393 | 0.9354 | 0.8193 | 0.9871 | 1.617 | 10.89 | 10.35 | 12.96 | 0.09565 | 0.09954 | 0.1096 | 0.02492 | 0.02396 | 0.03257 | 1.119 | 5787 | 2.36 | 3.869 | 2.887 | 5.284 | 0.8543 | 3.242 | 1.08 |
| stoichiometry + signal | UV-Vis | 707 | 67 | 1.277 | 1.086 | 1.39 | 0.009901 | 0.03603 | 0.009901 | 0.03603 | 0.01556 | 0.08062 | 0.7493 | 1.279 | 3.03 | 16.35 | 16.37 | 21.77 | 0.02567 | 0.03227 | 0.1072 | 0.03373 | 0.03348 | 0.06056 | 1.711 | 5.686 | 1.033 | 1.858 | 1.266 | 3.08 | 0.6579 | 4.268 | 1.096 |
| stoichiometry + signal | eDOS | 1600 | 1470 | 1.22 | 0.8123 | 1.31 | 0.2769 | 0.05656 | 0.2425 | 0.01975 | 0.2631 | 0.8363 | 0.6453 | 0.8206 | 1.654 | 12.78 | 11.4 | 14.17 | 0.02522 | 0.03133 | 0.05736 | 0.02846 | 0.02441 | 0.03553 | 1.041 | 4.515 | 1.112 | 2.04 | 1.329 | 3.277 | 0.8278 | 3.519 | 1.086 |
| stoichiometry + signal | XRD | 1600 | 1342 | 1.716 | 0.7966 | 1.776 | 0.305 | 0.07815 | 0.2581 | 0.02628 | 0.2969 | 0.7644 | 0.4961 | 0.6617 | 0.9936 | 9.452 | 7.205 | 10.26 | 0.0216 | 0.02676 | 0.03783 | 0.01938 | 0.01454 | 0.02152 | 1.105 | 9.61 | 1.011 | 1.875 | 1.194 | 2.698 | 0.8523 | 3.194 | 0.8887 |
| stoichiometry + signal | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | NQR | 1097 | 840 | 1.964 | 0.961 | 2.01 | 0.4066 | 0.08441 | 0.3364 | 0.03699 | 0.3947 | 0.7329 | 0.4928 | 0.5729 | 1.104 | 6.837 | 5.975 | 4.798 | 0.0319 | 0.02487 | 0.03648 | 0.01221 | 0.01094 | 0.009272 | 1.225 | 11.43 | 0.9948 | 1.87 | 1.18 | 2.36 | 0.9276 | 3.577 | 1.111 |
| stoichiometry + signal + space group | IR | 481 | 472 | 1.43 | 1.171 | 1.531 | 0.1913 | 0.2193 | 0.09771 | 0.03126 | 0.2744 | 0.632 | 0.6618 | 0.7937 | 2.124 | 9.368 | 7.245 | 13.42 | 0.02759 | 0.02234 | 0.06977 | 0.01703 | 0.01288 | 0.02881 | 1.586 | 7.562 | 1.219 | 2.16 | 1.447 | 2.827 | 0.7362 | 4.639 | 1.111 |
| stoichiometry + signal + space group | Raman | 508 | 491 | 2.139 | 1.787 | 2.224 | 0.04528 | 0.1671 | 0.02953 | 0.03654 | 0.09055 | 0.3228 | 1.388 | 1.997 | 3.158 | 13.95 | 12.29 | 17.73 | 0.06782 | 0.06558 | 0.08331 | 0.02626 | 0.02331 | 0.0387 | 13.73 | 8.942 | 1.058 | 1.915 | 1.326 | 4.678 | 0.597 | 5.675 | 1.12 |
| stoichiometry + signal + space group | INS | 1425 | 1416 | 1.025 | 0.821 | 1.116 | 0.5102 | 0.06704 | 0.4358 | 0.01812 | 0.4912 | 0.8442 | 0.4627 | 0.5419 | 1.083 | 5.727 | 5.613 | 5.697 | 0.0153 | 0.01791 | 0.04456 | 0.01125 | 0.01204 | 0.01164 | 1.649 | 4.442 | 0.9456 | 1.769 | 1.117 | 2.445 | 0.8719 | 3.654 | 1.113 |
| stoichiometry + signal + space group | UV-Vis | 707 | 698 | 1.398 | 1.106 | 1.501 | 0.2192 | 0.1708 | 0.1443 | 0.0424 | 0.2107 | 0.7228 | 0.7515 | 1.028 | 2.22 | 10.71 | 9.712 | 11.55 | 0.02913 | 0.03163 | 0.09015 | 0.01943 | 0.01843 | 0.02318 | 4.119 | 6.498 | 1.075 | 1.975 | 1.319 | 3.211 | 0.7154 | 4.133 | 1.141 |
| stoichiometry + signal + space group | eDOS | 1600 | 1593 | 1.075 | 0.7355 | 1.163 | 0.5269 | 0.07866 | 0.4369 | 0.02371 | 0.5419 | 0.8481 | 0.4334 | 0.549 | 1.145 | 6.23 | 5.217 | 5.688 | 0.01465 | 0.01731 | 0.03346 | 0.01227 | 0.01141 | 0.01212 | 1.189 | 4.196 | 1.203 | 2.179 | 1.488 | 4.507 | 0.9266 | 3.29 | 1.047 |
| stoichiometry + signal + space group | XRD | 1600 | 1593 | 1.379 | 0.7943 | 1.455 | 0.5244 | 0.09221 | 0.425 | 0.02811 | 0.5094 | 0.9463 | 0.3657 | 0.4377 | 0.9904 | 6.281 | 5.233 | 5.106 | 0.01204 | 0.01493 | 0.04198 | 0.01358 | 0.01215 | 0.01084 | 1.091 | 6.89 | 1.14 | 2.063 | 1.386 | 3.533 | 0.905 | 3.114 | 0.8753 |
| stoichiometry + signal + space group | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |

### EXP1 metrics: gemma-3-4b-it-unsloth-bnb-4bit

| information configuration | modality | counts.n_test | counts.by_status.scored | ccRMSD.value | ccRMSD.mean | PDD.root_mean_square | RMSE.AtomGen.match_rate_test_set | RMSE.AtomGen.mean_cartesian_rms_angstrom | RMSE.strict.match_rate_test_set | RMSE.strict.mean_cartesian_rms_angstrom | space_group.match_rate_test_set | composition.match_rate_test_set | MAE.average_mae.a | MAE.average_mae.b | MAE.average_mae.c | MAE.average_mae.alpha | MAE.average_mae.beta | MAE.average_mae.gamma | KLD.a | KLD.b | KLD.c | KLD.alpha | KLD.beta | KLD.gamma | density.mean | volume_per_atom.mean | aligned.aligned_rmse.mean | aligned.chamfer.mean | aligned.hausdorff.mean | aligned.sinkhorn.mean | aligned.matched_fraction.mean | XRD.wasserstein.mean | XRD.rwp.mean |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| stoichiometry | NQR | 1097 | 1094 | 1.297 | 0.7098 | 1.35 | 0.4038 | 0.07656 | 0.34 | 0.02885 | 0.3583 | 0.9863 | 0.4679 | 0.632 | 1.13 | 11.08 | 9.114 | 10.6 | 0.02355 | 0.02756 | 0.03993 | 0.02178 | 0.01657 | 0.02477 | 0.7759 | 5.061 | 0.9777 | 1.837 | 1.151 | 2.374 | 0.9126 | 2.978 | 0.9979 |
| stoichiometry | IR | 481 | 481 | 0.9893 | 0.7782 | 1.102 | 0.2578 | 0.1374 | 0.183 | 0.02783 | 0.289 | 0.9854 | 0.4865 | 0.7139 | 2.005 | 13.81 | 11.88 | 17.14 | 0.01668 | 0.02187 | 0.06069 | 0.02775 | 0.02297 | 0.04709 | 0.936 | 4.105 | 1.298 | 2.198 | 1.574 | 3.474 | 0.7927 | 3.631 | 1.031 |
| stoichiometry | Raman | 508 | 440 | 1.079 | 0.911 | 1.213 | 0.1654 | 0.09792 | 0.1358 | 0.04052 | 0.1811 | 0.7205 | 0.7046 | 0.9661 | 2.062 | 10.88 | 10.35 | 13.91 | 0.02169 | 0.02515 | 0.06851 | 0.02111 | 0.02113 | 0.03387 | 1.216 | 4.554 | 1.452 | 2.551 | 1.938 | 8.656 | 0.8439 | 3.863 | 1.038 |
| stoichiometry | INS | 1425 | 1423 | 3.305 | 0.77 | 3.327 | 0.4211 | 0.05449 | 0.3663 | 0.01657 | 0.374 | 0.9909 | 0.5267 | 0.7248 | 1.315 | 11.32 | 10.71 | 12.55 | 0.02914 | 0.03781 | 0.05962 | 0.02527 | 0.02358 | 0.03281 | 0.8293 | 56.38 | 0.9412 | 1.76 | 1.095 | 2.317 | 0.8381 | 3.098 | 1.053 |
| stoichiometry | UV-Vis | 707 | 641 | 1.147 | 0.8213 | 1.257 | 0.2277 | 0.1189 | 0.1726 | 0.03213 | 0.1796 | 0.8571 | 0.6969 | 0.8182 | 1.821 | 12.53 | 12.35 | 16.14 | 0.02544 | 0.02562 | 0.06 | 0.02509 | 0.02461 | 0.04015 | 0.8834 | 4.762 | 1.246 | 2.238 | 1.596 | 5.129 | 0.8206 | 3.423 | 1.054 |
| stoichiometry | eDOS | 1600 | 1600 | 1.177 | 0.7775 | 1.263 | 0.3194 | 0.07086 | 0.2687 | 0.01965 | 0.295 | 0.9819 | 0.6511 | 0.8169 | 1.759 | 13.39 | 11.75 | 13.47 | 0.0264 | 0.03119 | 0.07423 | 0.0304 | 0.026 | 0.03343 | 0.9585 | 4.219 | 1.131 | 2.076 | 1.351 | 3.367 | 0.8262 | 3.419 | 1.067 |
| stoichiometry | XRD | 1600 | 1590 | 2.852 | 0.8572 | 2.878 | 0.3713 | 0.0631 | 0.3219 | 0.02007 | 0.3394 | 0.9856 | 0.6167 | 0.7623 | 1.47 | 12.55 | 10.16 | 12.25 | 0.03116 | 0.03691 | 0.06116 | 0.02773 | 0.02287 | 0.02955 | 0.895 | 23.99 | 1.145 | 2.107 | 1.368 | 3.321 | 0.8904 | 3.346 | 1.046 |
| stoichiometry | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | NQR | 1097 | 1096 | 1.424 | 0.8788 | 1.484 | 0.5479 | 0.1075 | 0.4202 | 0.04081 | 0.5542 | 0.9918 | 0.4567 | 0.548 | 1.03 | 6.908 | 5.978 | 5.299 | 0.02241 | 0.01975 | 0.02974 | 0.0131 | 0.01147 | 0.0107 | 1.281 | 6.615 | 1.002 | 1.885 | 1.189 | 2.396 | 0.9256 | 3.52 | 1.122 |
| stoichiometry + space group | IR | 481 | 480 | 1.104 | 0.8418 | 1.194 | 0.3805 | 0.1476 | 0.264 | 0.03721 | 0.4137 | 0.9751 | 0.443 | 0.5792 | 1.494 | 7.906 | 7.01 | 9.34 | 0.01616 | 0.0158 | 0.04276 | 0.01632 | 0.0136 | 0.02007 | 1.323 | 5.006 | 1.415 | 2.43 | 1.744 | 4.357 | 0.8571 | 3.493 | 1.044 |
| stoichiometry + space group | Raman | 508 | 508 | 1.171 | 0.982 | 1.286 | 0.252 | 0.1445 | 0.1732 | 0.04869 | 0.378 | 0.872 | 0.5863 | 0.7792 | 1.718 | 6.445 | 5.273 | 8.075 | 0.01471 | 0.01552 | 0.04737 | 0.01047 | 0.009552 | 0.01424 | 1.378 | 4.799 | 1.644 | 2.859 | 2.214 | 10.51 | 0.9234 | 4.097 | 1.059 |
| stoichiometry + space group | INS | 1425 | 1421 | 0.7682 | 0.5596 | 0.8469 | 0.6674 | 0.06834 | 0.5761 | 0.0222 | 0.6316 | 0.9775 | 0.3032 | 0.3489 | 0.7631 | 5.448 | 5.215 | 4.624 | 0.008031 | 0.008836 | 0.02463 | 0.01163 | 0.01208 | 0.01035 | 0.8895 | 2.71 | 0.945 | 1.731 | 1.166 | 3.282 | 0.9588 | 2.689 | 0.9911 |
| stoichiometry + space group | UV-Vis | 707 | 706 | 1.081 | 0.8112 | 1.179 | 0.3904 | 0.1119 | 0.3069 | 0.03465 | 0.4809 | 0.9604 | 0.4991 | 0.6868 | 1.257 | 7.609 | 7.647 | 8.052 | 0.01514 | 0.0187 | 0.0329 | 0.01373 | 0.01493 | 0.01474 | 0.9637 | 4.781 | 1.31 | 2.352 | 1.673 | 5.926 | 0.8979 | 3.395 | 1.065 |
| stoichiometry + space group | eDOS | 1600 | 1599 | 1.225 | 0.8469 | 1.307 | 0.4806 | 0.08239 | 0.3869 | 0.02339 | 0.5225 | 0.9769 | 0.5247 | 0.5913 | 1.285 | 6.323 | 5.808 | 6.38 | 0.0183 | 0.01757 | 0.05277 | 0.01225 | 0.0126 | 0.01309 | 1.098 | 5.646 | 1.195 | 2.171 | 1.462 | 4.207 | 0.8902 | 3.499 | 1.117 |
| stoichiometry + space group | XRD | 1600 | 1589 | 1.685 | 0.6839 | 1.722 | 0.6125 | 0.07407 | 0.5169 | 0.02658 | 0.6556 | 0.9781 | 0.3757 | 0.4542 | 0.9131 | 5.498 | 4.664 | 4.537 | 0.01545 | 0.01823 | 0.03254 | 0.01085 | 0.01034 | 0.009904 | 0.8981 | 9.126 | 1.114 | 2.028 | 1.364 | 3.843 | 0.9709 | 3.068 | 1.02 |
| stoichiometry + space group | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | NQR | 1097 | 1093 | 1.688 | 1.003 | 1.745 | 0.3282 | 0.09999 | 0.2598 | 0.03216 | 0.2771 | 0.9891 | 0.5521 | 0.7808 | 1.332 | 11.42 | 9.654 | 12.09 | 0.02928 | 0.03584 | 0.04643 | 0.02061 | 0.01617 | 0.02574 | 1.128 | 8.607 | 1.023 | 1.929 | 1.202 | 2.216 | 0.8727 | 3.71 | 1.14 |
| stoichiometry + signal | IR | 481 | 478 | 1.071 | 0.8023 | 1.16 | 0.2744 | 0.124 | 0.2058 | 0.03085 | 0.2931 | 0.921 | 0.4418 | 0.6424 | 1.977 | 11 | 9.315 | 15.21 | 0.01508 | 0.02332 | 0.05472 | 0.02083 | 0.01783 | 0.03807 | 1.047 | 4.583 | 1.558 | 2.654 | 1.936 | 5.165 | 0.8972 | 3.8 | 1.028 |
| stoichiometry + signal | Raman | 508 | 506 | 1.22 | 1.07 | 1.375 | 0.1496 | 0.1054 | 0.122 | 0.04833 | 0.1535 | 0.8366 | 0.8099 | 1.3 | 2.501 | 14.22 | 13.81 | 17.24 | 0.02495 | 0.03142 | 0.06258 | 0.02813 | 0.02642 | 0.04326 | 1.428 | 5.91 | 1.17 | 2.099 | 1.517 | 5.413 | 0.6877 | 4.037 | 1.078 |
| stoichiometry + signal | INS | 1425 | 1424 | 1.55 | 0.6175 | 1.601 | 0.4912 | 0.04733 | 0.4456 | 0.01779 | 0.4316 | 0.9951 | 0.4142 | 0.5335 | 1.082 | 9.769 | 9.028 | 10.46 | 0.01824 | 0.02179 | 0.04494 | 0.02072 | 0.01975 | 0.02604 | 0.7769 | 8.117 | 0.9178 | 1.708 | 1.096 | 2.597 | 0.8914 | 2.853 | 1.006 |
| stoichiometry + signal | UV-Vis | 707 | 706 | 1.165 | 0.928 | 1.293 | 0.2051 | 0.1121 | 0.1584 | 0.03125 | 0.1881 | 0.9505 | 0.6854 | 1.001 | 2.356 | 12.96 | 12.93 | 18.23 | 0.02343 | 0.02708 | 0.0817 | 0.02459 | 0.02409 | 0.03761 | 1.195 | 4.816 | 1.136 | 2.065 | 1.429 | 4.217 | 0.7746 | 3.719 | 1.124 |
| stoichiometry + signal | eDOS | 1600 | 1534 | 1.183 | 0.7559 | 1.261 | 0.3056 | 0.06857 | 0.2562 | 0.01884 | 0.2838 | 0.9337 | 0.6141 | 0.7773 | 1.613 | 13.85 | 12.22 | 12.99 | 0.02366 | 0.02837 | 0.05598 | 0.03194 | 0.02716 | 0.03179 | 0.9903 | 4.267 | 1.146 | 2.098 | 1.375 | 3.545 | 0.8348 | 3.407 | 1.076 |
| stoichiometry + signal | XRD | 1600 | 1598 | 1.812 | 1.104 | 1.879 | 0.2506 | 0.08563 | 0.1981 | 0.0143 | 0.2269 | 0.975 | 0.6333 | 0.869 | 1.37 | 12.38 | 9.779 | 14.62 | 0.02213 | 0.0291 | 0.05028 | 0.02489 | 0.01952 | 0.02973 | 1.915 | 11.23 | 1.152 | 2.14 | 1.352 | 2.921 | 0.8229 | 4.169 | 1.18 |
| stoichiometry + signal | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | NQR | 1097 | 1097 | 2.036 | 1.151 | 2.088 | 0.4394 | 0.1403 | 0.2963 | 0.05226 | 0.4294 | 0.9909 | 0.6053 | 0.8299 | 1.406 | 8.858 | 7.539 | 6.745 | 0.03496 | 0.03832 | 0.05001 | 0.01673 | 0.01479 | 0.01288 | 1.672 | 11.59 | 1.048 | 1.973 | 1.236 | 2.379 | 0.8982 | 4 | 1.161 |
| stoichiometry + signal + space group | IR | 481 | 480 | 1.071 | 0.8098 | 1.167 | 0.3763 | 0.1426 | 0.2599 | 0.0334 | 0.4304 | 0.9709 | 0.4269 | 0.5296 | 1.431 | 6.407 | 5.257 | 7.994 | 0.01375 | 0.01567 | 0.03934 | 0.01052 | 0.009506 | 0.01923 | 1.081 | 4.475 | 1.436 | 2.436 | 1.774 | 4.376 | 0.8765 | 3.614 | 1.059 |
| stoichiometry + signal + space group | Raman | 508 | 502 | 1.102 | 0.8962 | 1.227 | 0.248 | 0.1112 | 0.1909 | 0.03816 | 0.3484 | 0.8346 | 0.5604 | 0.7328 | 1.625 | 6.568 | 5.495 | 7.263 | 0.01387 | 0.01489 | 0.05501 | 0.012 | 0.009921 | 0.0141 | 1.134 | 4.888 | 1.683 | 2.936 | 2.264 | 10.54 | 0.9175 | 3.828 | 1.052 |
| stoichiometry + signal + space group | INS | 1425 | 1421 | 0.7868 | 0.5935 | 0.8645 | 0.6351 | 0.06286 | 0.5516 | 0.02092 | 0.6063 | 0.9775 | 0.2934 | 0.3499 | 0.7682 | 5.579 | 5.416 | 4.784 | 0.007064 | 0.008449 | 0.02956 | 0.01157 | 0.01271 | 0.01022 | 0.8047 | 3.061 | 0.9567 | 1.771 | 1.151 | 2.932 | 0.9333 | 2.836 | 1.026 |
| stoichiometry + signal + space group | UV-Vis | 707 | 702 | 1.123 | 0.7937 | 1.213 | 0.4074 | 0.1284 | 0.3126 | 0.04417 | 0.4158 | 0.9406 | 0.5486 | 0.6765 | 1.228 | 7.731 | 6.995 | 7.515 | 0.01896 | 0.02005 | 0.03227 | 0.0151 | 0.01364 | 0.01503 | 1.012 | 4.877 | 1.379 | 2.471 | 1.788 | 6.363 | 0.9276 | 3.299 | 1.04 |
| stoichiometry + signal + space group | eDOS | 1600 | 1597 | 1.127 | 0.8025 | 1.216 | 0.4931 | 0.07369 | 0.4119 | 0.02416 | 0.5325 | 0.9669 | 0.4895 | 0.5397 | 1.139 | 6.943 | 6.313 | 6.542 | 0.01656 | 0.01561 | 0.0301 | 0.01493 | 0.01438 | 0.01524 | 1.031 | 4.996 | 1.149 | 2.101 | 1.391 | 3.987 | 0.8871 | 3.414 | 1.098 |
| stoichiometry + signal + space group | XRD | 1600 | 1582 | 1.506 | 0.5943 | 1.551 | 0.6231 | 0.08285 | 0.5244 | 0.03087 | 0.6188 | 0.9731 | 0.2968 | 0.3259 | 0.6232 | 5.25 | 4.598 | 4.46 | 0.0135 | 0.01239 | 0.022 | 0.0106 | 0.01054 | 0.009686 | 0.7227 | 7.892 | 1.072 | 1.939 | 1.317 | 3.732 | 0.9645 | 2.492 | 0.7413 |
| stoichiometry + signal + space group | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |

### EXP1 metrics: gemma-3-12b-it-unsloth-bnb-4bit

| information configuration | modality | counts.n_test | counts.by_status.scored | ccRMSD.value | ccRMSD.mean | PDD.root_mean_square | RMSE.AtomGen.match_rate_test_set | RMSE.AtomGen.mean_cartesian_rms_angstrom | RMSE.strict.match_rate_test_set | RMSE.strict.mean_cartesian_rms_angstrom | space_group.match_rate_test_set | composition.match_rate_test_set | MAE.average_mae.a | MAE.average_mae.b | MAE.average_mae.c | MAE.average_mae.alpha | MAE.average_mae.beta | MAE.average_mae.gamma | KLD.a | KLD.b | KLD.c | KLD.alpha | KLD.beta | KLD.gamma | density.mean | volume_per_atom.mean | aligned.aligned_rmse.mean | aligned.chamfer.mean | aligned.hausdorff.mean | aligned.sinkhorn.mean | aligned.matched_fraction.mean | XRD.wasserstein.mean | XRD.rwp.mean |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| stoichiometry | NQR | 1097 | 1097 | 1.683 | 1.159 | 1.745 | 0.1805 | 0.1358 | 0.1139 | 0.03447 | 0.1541 | 0.9772 | 0.633 | 0.931 | 1.778 | 12.91 | 10.45 | 13.86 | 0.02894 | 0.03565 | 0.07012 | 0.02328 | 0.01746 | 0.0264 | 1.562 | 9.075 | 1.02 | 1.931 | 1.174 | 2.056 | 0.8115 | 4.476 | 1.205 |
| stoichiometry | IR | 481 | 481 | 1.07 | 0.8724 | 1.203 | 0.185 | 0.1445 | 0.1268 | 0.02498 | 0.2017 | 0.9418 | 0.5949 | 0.9354 | 2.407 | 13.63 | 11.96 | 20.79 | 0.02015 | 0.03049 | 0.07784 | 0.02642 | 0.02359 | 0.05703 | 1.049 | 4.721 | 1.336 | 2.348 | 1.611 | 3.446 | 0.7492 | 3.973 | 1.091 |
| stoichiometry | Raman | 508 | 379 | 1.002 | 0.8467 | 1.143 | 0.128 | 0.1114 | 0.1043 | 0.04337 | 0.1555 | 0.6555 | 0.665 | 0.9798 | 2.374 | 10.95 | 10.19 | 13.92 | 0.01976 | 0.02477 | 0.09064 | 0.01949 | 0.01767 | 0.02995 | 0.9401 | 4.475 | 1.522 | 2.685 | 2.051 | 9.287 | 0.8548 | 3.588 | 1.029 |
| stoichiometry | INS | 1425 | 1424 | 0.7826 | 0.6002 | 0.8598 | 0.4709 | 0.05293 | 0.4091 | 0.01562 | 0.3986 | 0.9965 | 0.4405 | 0.567 | 1.152 | 11.28 | 10.69 | 12.07 | 0.01641 | 0.0211 | 0.04764 | 0.02588 | 0.02447 | 0.03135 | 0.7592 | 2.665 | 0.9158 | 1.707 | 1.078 | 2.332 | 0.861 | 2.922 | 0.9986 |
| stoichiometry | UV-Vis | 707 | 705 | 1.041 | 0.7736 | 1.138 | 0.2447 | 0.1011 | 0.1952 | 0.03344 | 0.215 | 0.9307 | 0.6542 | 0.8797 | 1.982 | 11.94 | 11.33 | 14.93 | 0.02296 | 0.02791 | 0.08372 | 0.02331 | 0.02199 | 0.03625 | 0.9231 | 3.976 | 1.171 | 2.116 | 1.494 | 4.843 | 0.826 | 3.236 | 1.057 |
| stoichiometry | eDOS | 1600 | 1598 | 1.218 | 0.8294 | 1.305 | 0.3013 | 0.06666 | 0.2525 | 0.0233 | 0.2906 | 0.9925 | 0.6177 | 0.7842 | 1.806 | 11.35 | 9.871 | 13.27 | 0.02325 | 0.02753 | 0.07971 | 0.02424 | 0.02052 | 0.03062 | 1.027 | 4.804 | 1.04 | 1.926 | 1.234 | 3.095 | 0.8096 | 3.558 | 1.109 |
| stoichiometry | XRD | 1600 | 1595 | 2.83 | 0.842 | 2.857 | 0.3531 | 0.05818 | 0.3113 | 0.02492 | 0.3325 | 0.9838 | 0.5803 | 0.752 | 1.457 | 12.19 | 10.08 | 13.12 | 0.02816 | 0.03477 | 0.0577 | 0.02621 | 0.02232 | 0.03255 | 0.8499 | 23.59 | 1.137 | 2.093 | 1.344 | 3.142 | 0.87 | 3.246 | 1.054 |
| stoichiometry | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | NQR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | IR | 481 | 481 | 0.9791 | 0.7604 | 1.077 | 0.3784 | 0.1066 | 0.2911 | 0.02637 | 0.42 | 0.973 | 0.4134 | 0.4588 | 1.324 | 7.069 | 5.76 | 7.972 | 0.01439 | 0.01125 | 0.04138 | 0.01231 | 0.01062 | 0.01797 | 0.886 | 4.354 | 1.419 | 2.428 | 1.737 | 4.513 | 0.8697 | 3.509 | 1.032 |
| stoichiometry + space group | Raman | 508 | 507 | 1.086 | 0.9271 | 1.225 | 0.2146 | 0.1306 | 0.1575 | 0.04144 | 0.3287 | 0.8996 | 0.6155 | 0.8596 | 1.691 | 7.038 | 6.378 | 7.488 | 0.01664 | 0.01873 | 0.04071 | 0.01196 | 0.01106 | 0.01525 | 1.235 | 4.874 | 1.479 | 2.608 | 1.965 | 8.58 | 0.8409 | 3.625 | 1.045 |
| stoichiometry + space group | INS | 1425 | 1425 | 0.7147 | 0.5353 | 0.7919 | 0.6526 | 0.05813 | 0.5754 | 0.01948 | 0.6225 | 0.9888 | 0.2981 | 0.3652 | 0.7402 | 5.609 | 5.259 | 4.632 | 0.008012 | 0.009636 | 0.02634 | 0.01195 | 0.0127 | 0.0101 | 0.7873 | 2.552 | 0.9288 | 1.712 | 1.128 | 3.053 | 0.945 | 2.599 | 0.9972 |
| stoichiometry + space group | UV-Vis | 707 | 707 | 1.033 | 0.737 | 1.12 | 0.4455 | 0.1306 | 0.331 | 0.0419 | 0.4498 | 0.9547 | 0.4859 | 0.5984 | 1.168 | 6.699 | 6.214 | 6.868 | 0.01419 | 0.01464 | 0.02757 | 0.01186 | 0.01122 | 0.0124 | 0.8876 | 4.496 | 1.248 | 2.257 | 1.6 | 5.635 | 0.9033 | 3.106 | 1.062 |
| stoichiometry + space group | eDOS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | XRD | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | NQR | 1097 | 1095 | 2.034 | 1.395 | 2.088 | 0.1541 | 0.12 | 0.1076 | 0.036 | 0.1386 | 0.9872 | 0.7122 | 0.9627 | 1.858 | 14.23 | 11.71 | 13.76 | 0.03325 | 0.03786 | 0.07078 | 0.02585 | 0.01964 | 0.02659 | 1.931 | 12.75 | 1.066 | 2.026 | 1.22 | 2.107 | 0.8072 | 4.51 | 1.202 |
| stoichiometry + signal | IR | 481 | 481 | 1.071 | 0.8681 | 1.219 | 0.2287 | 0.1374 | 0.1642 | 0.04261 | 0.2578 | 0.9751 | 0.5083 | 0.8458 | 2.099 | 11.24 | 9.162 | 16.44 | 0.01737 | 0.0278 | 0.07452 | 0.02291 | 0.01887 | 0.04198 | 1.091 | 4.265 | 1.334 | 2.307 | 1.643 | 3.594 | 0.7921 | 4.063 | 1.054 |
| stoichiometry + signal | INS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | UV-Vis | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | NQR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | IR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | Raman | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | UV-Vis | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | XRD | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | STEM | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |

### EXP2 metrics: Qwen3-8B-unsloth-bnb-4bit, text model, signal as text

| information configuration | modality | counts.n_test | counts.by_status.scored | ccRMSD.value | ccRMSD.mean | PDD.root_mean_square | RMSE.AtomGen.match_rate_test_set | RMSE.AtomGen.mean_cartesian_rms_angstrom | RMSE.strict.match_rate_test_set | RMSE.strict.mean_cartesian_rms_angstrom | space_group.match_rate_test_set | composition.match_rate_test_set | MAE.average_mae.a | MAE.average_mae.b | MAE.average_mae.c | MAE.average_mae.alpha | MAE.average_mae.beta | MAE.average_mae.gamma | KLD.a | KLD.b | KLD.c | KLD.alpha | KLD.beta | KLD.gamma | density.mean | volume_per_atom.mean | aligned.aligned_rmse.mean | aligned.chamfer.mean | aligned.hausdorff.mean | aligned.sinkhorn.mean | aligned.matched_fraction.mean | XRD.wasserstein.mean | XRD.rwp.mean |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| stoichiometry | XRD | 352 | 351 | 1.169 | 0.9605 | 1.251 | 0.25 | 0.1021 | 0.1875 | 0.01701 | 0.2159 | 0.9773 | 0.7646 | 1.038 | 1.867 | 14.88 | 12.83 | 15.69 | 0.03113 | 0.04198 | 0.08521 | 0.03308 | 0.02809 | 0.03828 | 1.839 | 4.833 | 1.141 | 2.108 | 1.35 | 3.004 | 0.8448 | 4.228 | 1.164 |
| stoichiometry + space group | XRD | 352 | 350 | 1.208 | 1.018 | 1.304 | 0.4091 | 0.09265 | 0.304 | 0.02839 | 0.4233 | 0.946 | 0.7341 | 0.7258 | 1.532 | 10.23 | 8.686 | 10.01 | 0.0293 | 0.02108 | 0.05469 | 0.02194 | 0.01972 | 0.02048 | 1.87 | 5.608 | 1.261 | 2.308 | 1.528 | 3.608 | 0.9003 | 4.278 | 1.171 |
| stoichiometry + signal | XRD | 352 | 352 | 1.093 | 0.9055 | 1.18 | 0.2756 | 0.1368 | 0.1903 | 0.03643 | 0.2472 | 0.9489 | 0.6646 | 1.004 | 1.625 | 12.04 | 10.11 | 12.9 | 0.02668 | 0.03976 | 0.06548 | 0.02407 | 0.02132 | 0.02678 | 1.402 | 4.628 | 1.184 | 2.16 | 1.407 | 3.24 | 0.8479 | 4.041 | 1.135 |
| stoichiometry + signal + space group | XRD | 352 | 351 | 1.105 | 0.8806 | 1.172 | 0.4943 | 0.1154 | 0.3636 | 0.02661 | 0.4886 | 0.9773 | 0.5347 | 0.6018 | 1.196 | 7.372 | 5.409 | 5.589 | 0.01911 | 0.01782 | 0.04413 | 0.01444 | 0.01142 | 0.01148 | 1.79 | 4.865 | 1.23 | 2.246 | 1.501 | 3.783 | 0.9313 | 3.846 | 1.138 |
| stoichiometry | STEM | 352 | 352 | 1.351 | 0.9513 | 1.396 | 0.7585 | 0.09037 | 0.7188 | 0.08909 | 0.554 | 0.9972 | 0.2292 | 0.2747 | 0.5478 | 0 | 0 | 6.766 | 0.005041 | 0.007089 | 0.00159 | 0 | 0 | 0.007565 | 0.2368 | 9.089 | 0.4999 | 0.9542 | 0.576 | 1.347 | 0.9809 | 3.722 | 0.3004 |
| stoichiometry + space group | STEM | 352 | 352 | 1.134 | 0.6738 | 1.165 | 0.9574 | 0.06421 | 0.9176 | 0.05955 | 0.8295 | 0.9943 | 0.2221 | 0.2214 | 0.2918 | 0 | 0 | 0.9298 | 0.005866 | 0.004649 | 0.0004923 | 0 | 0 | 0.0006774 | 0.2046 | 8.273 | 0.3693 | 0.7077 | 0.4245 | 1.072 | 0.988 | 2.328 | 0.1999 |
| stoichiometry + signal | STEM | 352 | 351 | 0.9597 | 0.6148 | 1.007 | 0.9034 | 0.07985 | 0.858 | 0.07667 | 0.696 | 0.983 | 0.1464 | 0.1898 | 0.395 | 0 | 0 | 1.61 | 0.003743 | 0.005046 | 0.0007602 | 0 | 0 | 0.001623 | 0.1546 | 5.856 | 0.3914 | 0.7514 | 0.4517 | 1.092 | 0.9879 | 2.594 | 0.2309 |
| stoichiometry + signal + space group | STEM | 352 | 350 | 0.9541 | 0.5278 | 0.9881 | 0.9432 | 0.05347 | 0.9062 | 0.05016 | 0.8381 | 0.9773 | 0.147 | 0.194 | 0.2276 | 0 | 0 | 0.6333 | 0.003251 | 0.004922 | 0.0003282 | 0 | 0 | 0.0003816 | 0.1438 | 5.691 | 0.3711 | 0.7079 | 0.432 | 1.138 | 0.9945 | 1.713 | 0.1576 |
| stoichiometry | IR | 352 | 352 | 1.028 | 0.8264 | 1.136 | 0.233 | 0.09404 | 0.1875 | 0.02551 | 0.2528 | 0.9517 | 0.5819 | 0.7144 | 1.827 | 13.9 | 12.08 | 17.73 | 0.02185 | 0.02261 | 0.05501 | 0.03002 | 0.02462 | 0.04605 | 1.01 | 4.708 | 1.346 | 2.405 | 1.655 | 4.083 | 0.8244 | 3.615 | 1.074 |
| stoichiometry + space group | IR | 352 | 351 | 1.093 | 0.8421 | 1.199 | 0.3608 | 0.104 | 0.2869 | 0.02402 | 0.4261 | 0.9688 | 0.4961 | 0.5795 | 1.34 | 7.21 | 6.691 | 8.12 | 0.01716 | 0.0166 | 0.03128 | 0.01366 | 0.01296 | 0.01811 | 1.267 | 5.243 | 1.381 | 2.405 | 1.681 | 4.256 | 0.8542 | 3.665 | 1.065 |
| stoichiometry + signal | IR | 352 | 350 | 0.9327 | 0.7723 | 1.052 | 0.2756 | 0.1302 | 0.2045 | 0.03465 | 0.2756 | 0.9034 | 0.5294 | 0.6244 | 1.663 | 12.55 | 10.91 | 15.03 | 0.0169 | 0.01734 | 0.03984 | 0.02605 | 0.02217 | 0.03736 | 0.8668 | 4.271 | 1.419 | 2.522 | 1.749 | 4.601 | 0.8508 | 3.513 | 1.073 |
| stoichiometry + signal + space group | IR | 352 | 351 | 1.035 | 0.8478 | 1.13 | 0.3892 | 0.1181 | 0.2983 | 0.04468 | 0.4403 | 0.9574 | 0.4718 | 0.5654 | 1.363 | 7 | 5.617 | 8.141 | 0.01225 | 0.01402 | 0.02787 | 0.01409 | 0.01174 | 0.01889 | 1.03 | 4.973 | 1.437 | 2.529 | 1.79 | 5.024 | 0.9163 | 3.598 | 1.097 |
| stoichiometry | Raman | 352 | 352 | 1.208 | 1.066 | 1.36 | 0.09091 | 0.1426 | 0.0625 | 0.04351 | 0.108 | 0.8182 | 0.9562 | 1.521 | 3.679 | 12.93 | 11.38 | 19.75 | 0.02933 | 0.03391 | 0.1879 | 0.0247 | 0.02215 | 0.04432 | 1.271 | 5.907 | 1.115 | 2.037 | 1.443 | 5.461 | 0.6372 | 3.895 | 1.074 |
| stoichiometry + space group | Raman | 352 | 349 | 1.174 | 1.038 | 1.33 | 0.1392 | 0.1708 | 0.09091 | 0.05488 | 0.2443 | 0.804 | 0.7931 | 0.9957 | 2.078 | 7.727 | 6.614 | 9.974 | 0.02208 | 0.01839 | 0.03819 | 0.01259 | 0.01124 | 0.01631 | 1.387 | 6.159 | 1.555 | 2.707 | 2.096 | 9.837 | 0.798 | 4.292 | 1.089 |
| stoichiometry + signal | Raman | 352 | 351 | 1.248 | 1.079 | 1.385 | 0.08523 | 0.1582 | 0.05682 | 0.03564 | 0.108 | 0.858 | 1.037 | 1.511 | 2.86 | 13 | 12.02 | 17.06 | 0.03522 | 0.03499 | 0.07501 | 0.0223 | 0.01922 | 0.03428 | 1.644 | 6.52 | 1.153 | 2.064 | 1.526 | 6.045 | 0.6658 | 4.072 | 1.089 |
| stoichiometry + signal + space group | Raman | 352 | 352 | 1.142 | 1.002 | 1.287 | 0.1364 | 0.1167 | 0.1108 | 0.04632 | 0.267 | 0.7955 | 0.7385 | 0.9389 | 2.094 | 6.426 | 5.808 | 8.271 | 0.01964 | 0.02001 | 0.03868 | 0.009666 | 0.009465 | 0.0137 | 1.255 | 5.26 | 1.697 | 2.931 | 2.286 | 11.31 | 0.8641 | 3.909 | 1.084 |
| stoichiometry | INS | 352 | 352 | 0.9826 | 0.8164 | 1.064 | 0.2812 | 0.04654 | 0.25 | 0.01568 | 0.2472 | 0.9545 | 0.5324 | 0.7162 | 1.522 | 14.61 | 13.51 | 15.1 | 0.01684 | 0.02465 | 0.05711 | 0.03372 | 0.03019 | 0.03929 | 1.238 | 3.798 | 0.9974 | 1.881 | 1.168 | 2.539 | 0.8173 | 3.781 | 1.13 |
| stoichiometry + space group | INS | 352 | 352 | 0.9245 | 0.7413 | 0.9986 | 0.5682 | 0.08975 | 0.4744 | 0.02644 | 0.5199 | 0.929 | 0.4135 | 0.5321 | 0.9078 | 7.987 | 7.386 | 6.254 | 0.01126 | 0.0162 | 0.02546 | 0.01803 | 0.01631 | 0.01327 | 1.386 | 3.808 | 1.102 | 2.021 | 1.338 | 3.659 | 0.9468 | 3.448 | 1.107 |
| stoichiometry + signal | INS | 352 | 352 | 1.128 | 0.9443 | 1.224 | 0.2188 | 0.08523 | 0.1648 | 0.003763 | 0.179 | 0.9631 | 0.5974 | 0.8323 | 1.765 | 19.12 | 18.29 | 20.01 | 0.0194 | 0.0265 | 0.05745 | 0.03887 | 0.03713 | 0.04856 | 1.688 | 4.51 | 1.046 | 1.949 | 1.232 | 2.445 | 0.7824 | 4.213 | 1.166 |
| stoichiometry + signal + space group | INS | 352 | 352 | 1.013 | 0.8057 | 1.081 | 0.5256 | 0.08898 | 0.4318 | 0.02682 | 0.483 | 0.9574 | 0.449 | 0.5605 | 1.074 | 6.516 | 6.514 | 5.757 | 0.01417 | 0.01876 | 0.03394 | 0.01346 | 0.01368 | 0.01101 | 1.612 | 4.267 | 1.075 | 2.007 | 1.281 | 3.139 | 0.8944 | 3.699 | 1.122 |
| stoichiometry | UV-Vis | 352 | 350 | 1.057 | 0.8773 | 1.179 | 0.1989 | 0.09174 | 0.1591 | 0.03206 | 0.1903 | 0.9403 | 0.6625 | 0.9538 | 2.228 | 15.4 | 14.28 | 18.71 | 0.01903 | 0.02574 | 0.0689 | 0.03282 | 0.02941 | 0.04472 | 1.022 | 4.521 | 1.097 | 2.007 | 1.347 | 3.787 | 0.7321 | 3.505 | 1.107 |
| stoichiometry + space group | UV-Vis | 352 | 347 | 1.053 | 0.8725 | 1.161 | 0.2841 | 0.1343 | 0.2159 | 0.05317 | 0.3977 | 0.8551 | 0.5958 | 0.8372 | 1.613 | 6.92 | 5.94 | 8.869 | 0.02005 | 0.02125 | 0.0402 | 0.01231 | 0.01007 | 0.01881 | 1.159 | 5.022 | 1.257 | 2.291 | 1.581 | 5.06 | 0.8139 | 3.643 | 1.098 |
| stoichiometry + signal | UV-Vis | 352 | 352 | 1.109 | 0.9488 | 1.248 | 0.1648 | 0.1371 | 0.1165 | 0.02528 | 0.1392 | 0.9403 | 0.7708 | 1.036 | 2.361 | 13.8 | 13.02 | 19 | 0.0279 | 0.02904 | 0.07792 | 0.02664 | 0.02556 | 0.04685 | 1.169 | 4.64 | 1.086 | 1.983 | 1.363 | 3.877 | 0.7257 | 3.678 | 1.142 |
| stoichiometry + signal + space group | UV-Vis | 352 | 352 | 1.012 | 0.8168 | 1.122 | 0.3381 | 0.1285 | 0.2472 | 0.02963 | 0.3949 | 0.8864 | 0.5131 | 0.6964 | 1.301 | 8.177 | 7.056 | 7.95 | 0.01537 | 0.01798 | 0.03566 | 0.01671 | 0.01467 | 0.0164 | 1.087 | 4.605 | 1.472 | 2.638 | 1.899 | 7.359 | 0.9284 | 3.547 | 1.073 |
| stoichiometry | eDOS | 352 | 352 | 1.78 | 1.018 | 1.835 | 0.25 | 0.05532 | 0.2216 | 0.01862 | 0.2301 | 0.9517 | 0.781 | 0.9871 | 1.65 | 13.12 | 11.58 | 14.34 | 0.03635 | 0.04749 | 0.05705 | 0.02829 | 0.02505 | 0.03384 | 1.404 | 8.974 | 1.314 | 2.433 | 1.569 | 4.191 | 0.8672 | 4.04 | 1.167 |
| stoichiometry + space group | eDOS | 352 | 350 | 1.387 | 0.9508 | 1.453 | 0.446 | 0.09762 | 0.3551 | 0.02923 | 0.5085 | 0.9205 | 0.6147 | 0.6868 | 1.318 | 7.478 | 7.045 | 8.546 | 0.02288 | 0.02142 | 0.04471 | 0.01342 | 0.01575 | 0.01866 | 1.483 | 6.476 | 1.333 | 2.447 | 1.612 | 4.352 | 0.9133 | 3.947 | 1.166 |
| stoichiometry + signal | eDOS | 352 | 352 | 1.294 | 0.9749 | 1.4 | 0.2159 | 0.06084 | 0.1875 | 0.01229 | 0.2045 | 0.9148 | 0.7496 | 0.9707 | 1.948 | 16.27 | 14.48 | 16.45 | 0.03036 | 0.0358 | 0.06904 | 0.03593 | 0.03181 | 0.04335 | 1.515 | 5.364 | 1.17 | 2.175 | 1.374 | 3.318 | 0.8168 | 4.14 | 1.186 |
| stoichiometry + signal + space group | eDOS | 352 | 352 | 1.4 | 0.9933 | 1.458 | 0.4432 | 0.1056 | 0.3352 | 0.03017 | 0.4915 | 0.9318 | 0.6598 | 0.765 | 1.472 | 8.144 | 6.983 | 8.23 | 0.02982 | 0.02652 | 0.04809 | 0.0161 | 0.01495 | 0.02087 | 1.721 | 6.691 | 1.2 | 2.207 | 1.449 | 3.555 | 0.8677 | 4.027 | 1.188 |
| stoichiometry | NQR | 352 | 352 | 1.538 | 1.105 | 1.596 | 0.2358 | 0.1099 | 0.1818 | 0.04118 | 0.2102 | 0.9744 | 0.6713 | 0.9555 | 1.699 | 12.74 | 10.38 | 14.16 | 0.02921 | 0.03723 | 0.05529 | 0.02193 | 0.01759 | 0.03044 | 1.891 | 7.928 | 0.9797 | 1.851 | 1.134 | 2.09 | 0.8322 | 4.22 | 1.204 |
| stoichiometry + space group | NQR | 352 | 351 | 1.521 | 1.059 | 1.569 | 0.5142 | 0.1358 | 0.3438 | 0.04585 | 0.4545 | 0.9688 | 0.6146 | 0.7572 | 1.421 | 7.655 | 6.08 | 6.162 | 0.0298 | 0.02935 | 0.04788 | 0.01393 | 0.01153 | 0.01191 | 1.729 | 7.598 | 1.065 | 1.976 | 1.277 | 2.484 | 0.9039 | 4.058 | 1.195 |
| stoichiometry + signal | NQR | 352 | 350 | 1.521 | 1.089 | 1.578 | 0.2244 | 0.1266 | 0.1591 | 0.04784 | 0.2017 | 0.9688 | 0.6573 | 0.9324 | 1.923 | 13.81 | 11.48 | 14.82 | 0.02922 | 0.03757 | 0.05649 | 0.02576 | 0.02117 | 0.0361 | 2.045 | 7.42 | 0.9526 | 1.8 | 1.101 | 2.036 | 0.8269 | 4.224 | 1.194 |
| stoichiometry + signal + space group | NQR | 352 | 351 | 2.085 | 1.459 | 2.127 | 0.375 | 0.1315 | 0.2415 | 0.05009 | 0.3466 | 0.9659 | 0.8257 | 1.033 | 2.013 | 7.62 | 6.659 | 6.814 | 0.04553 | 0.04328 | 0.07079 | 0.0141 | 0.01321 | 0.0132 | 3.227 | 12.21 | 0.9827 | 1.859 | 1.124 | 2.053 | 0.8391 | 4.921 | 1.241 |

### EXP2 metrics: Qwen3-VL-8B-Instruct-unsloth-bnb-4bit, vision model, signal as text

| information configuration | modality | counts.n_test | counts.by_status.scored | ccRMSD.value | ccRMSD.mean | PDD.root_mean_square | RMSE.AtomGen.match_rate_test_set | RMSE.AtomGen.mean_cartesian_rms_angstrom | RMSE.strict.match_rate_test_set | RMSE.strict.mean_cartesian_rms_angstrom | space_group.match_rate_test_set | composition.match_rate_test_set | MAE.average_mae.a | MAE.average_mae.b | MAE.average_mae.c | MAE.average_mae.alpha | MAE.average_mae.beta | MAE.average_mae.gamma | KLD.a | KLD.b | KLD.c | KLD.alpha | KLD.beta | KLD.gamma | density.mean | volume_per_atom.mean | aligned.aligned_rmse.mean | aligned.chamfer.mean | aligned.hausdorff.mean | aligned.sinkhorn.mean | aligned.matched_fraction.mean | XRD.wasserstein.mean | XRD.rwp.mean |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| stoichiometry | XRD | 352 | 352 | 1.145 | 0.9553 | 1.235 | 0.233 | 0.1001 | 0.179 | 0.01776 | 0.196 | 0.9489 | 0.7115 | 0.9007 | 1.933 | 14.71 | 13.12 | 15.03 | 0.02647 | 0.03246 | 0.08092 | 0.03265 | 0.0297 | 0.0364 | 1.532 | 4.709 | 1.236 | 2.285 | 1.467 | 3.273 | 0.8434 | 4.148 | 1.154 |
| stoichiometry + space group | XRD | 352 | 352 | 1.251 | 0.9772 | 1.333 | 0.4034 | 0.1157 | 0.2955 | 0.02835 | 0.446 | 0.9744 | 0.6135 | 0.7872 | 1.737 | 8.693 | 6.987 | 7.216 | 0.02681 | 0.0236 | 0.06142 | 0.01704 | 0.01563 | 0.01518 | 2.839 | 5.922 | 1.28 | 2.354 | 1.542 | 3.675 | 0.8896 | 4.237 | 1.16 |
| stoichiometry + signal | XRD | 352 | 350 | 1.128 | 0.9569 | 1.215 | 0.2557 | 0.1192 | 0.1761 | 0.02537 | 0.2188 | 0.9801 | 0.6426 | 0.9297 | 1.536 | 12.82 | 10.52 | 14.45 | 0.02252 | 0.03346 | 0.0604 | 0.02841 | 0.02199 | 0.03013 | 1.615 | 4.711 | 1.182 | 2.179 | 1.399 | 3.073 | 0.8393 | 4.042 | 1.157 |
| stoichiometry + signal + space group | XRD | 352 | 346 | 1.348 | 0.9516 | 1.407 | 0.4801 | 0.105 | 0.3835 | 0.03694 | 0.5 | 0.9318 | 0.59 | 0.581 | 1.095 | 6.819 | 5.909 | 6.097 | 0.02277 | 0.01675 | 0.03879 | 0.0143 | 0.01339 | 0.013 | 1.54 | 7.006 | 1.232 | 2.249 | 1.509 | 3.732 | 0.9321 | 3.776 | 1.06 |
| stoichiometry | STEM | 352 | 351 | 1.36 | 0.9546 | 1.398 | 0.7415 | 0.09977 | 0.6676 | 0.09155 | 0.5426 | 0.9915 | 0.2275 | 0.272 | 0.5724 | 0 | 0 | 6.532 | 0.005004 | 0.00663 | 0.001394 | 0 | 0 | 0.007024 | 0.2501 | 9.209 | 0.4967 | 0.953 | 0.5675 | 1.328 | 0.9886 | 3.783 | 0.312 |
| stoichiometry + space group | STEM | 352 | 352 | 0.8942 | 0.5652 | 0.9263 | 0.9716 | 0.04922 | 0.9403 | 0.04678 | 0.8977 | 0.9915 | 0.1899 | 0.2011 | 0.2276 | 0 | 0 | 0.5798 | 0.00498 | 0.004585 | 0.0003231 | 0 | 0 | 0.0003243 | 0.1637 | 6.312 | 0.3386 | 0.6438 | 0.3967 | 1.012 | 0.9962 | 2.119 | 0.1707 |
| stoichiometry + signal | STEM | 352 | 352 | 1.261 | 0.7792 | 1.304 | 0.892 | 0.08344 | 0.8409 | 0.08259 | 0.6705 | 0.9688 | 0.1916 | 0.2581 | 0.4618 | 0 | 0 | 1.453 | 0.005247 | 0.007624 | 0.001095 | 0 | 0 | 0.001348 | 0.2 | 8.248 | 0.4025 | 0.7761 | 0.4602 | 1.092 | 0.9782 | 3.019 | 0.2564 |
| stoichiometry + signal + space group | STEM | 352 | 351 | 3.003 | 0.5871 | 3.013 | 0.9602 | 0.047 | 0.9261 | 0.04723 | 0.8892 | 0.9801 | 0.1499 | 0.2739 | 0.3167 | 0.08547 | 0 | 0.8021 | 0.007374 | 0.02756 | 0.002746 | 0.0001296 | 0 | 0.0005783 | 0.108 | 38.57 | 0.3634 | 0.6503 | 0.4214 | 1.054 | 0.9917 | 1.764 | 0.1463 |
| stoichiometry | IR | 352 | 352 | 1.058 | 0.8419 | 1.164 | 0.2301 | 0.1067 | 0.1818 | 0.03174 | 0.2557 | 0.9119 | 0.5513 | 0.6723 | 1.64 | 12.75 | 11.59 | 15.7 | 0.01871 | 0.02274 | 0.0403 | 0.02632 | 0.0229 | 0.038 | 1.047 | 4.558 | 1.449 | 2.525 | 1.811 | 4.552 | 0.8548 | 3.595 | 1.078 |
| stoichiometry + space group | IR | 352 | 352 | 1.11 | 0.8841 | 1.207 | 0.3693 | 0.1477 | 0.2557 | 0.04725 | 0.4034 | 0.9744 | 0.5606 | 0.6677 | 1.875 | 6.599 | 5.905 | 8.526 | 0.01834 | 0.01627 | 0.03715 | 0.011 | 0.0101 | 0.01771 | 1.265 | 5.264 | 1.317 | 2.29 | 1.642 | 4.055 | 0.8389 | 3.599 | 1.126 |
| stoichiometry + signal | IR | 352 | 350 | 1.155 | 0.9189 | 1.25 | 0.2017 | 0.1313 | 0.1534 | 0.03916 | 0.2131 | 0.9517 | 0.6148 | 0.793 | 1.92 | 12.12 | 10.8 | 14.96 | 0.02124 | 0.02495 | 0.04977 | 0.02438 | 0.02075 | 0.03688 | 1.132 | 5.05 | 1.301 | 2.26 | 1.598 | 3.693 | 0.7855 | 3.953 | 1.066 |
| stoichiometry + signal + space group | IR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry | Raman | 352 | 349 | 1.165 | 1.028 | 1.316 | 0.08807 | 0.12 | 0.0625 | 0.07271 | 0.08523 | 0.8011 | 1.097 | 1.775 | 3.756 | 13.96 | 12.32 | 19.18 | 0.03317 | 0.03979 | 0.106 | 0.0239 | 0.02152 | 0.04154 | 1.552 | 5.199 | 1.07 | 1.92 | 1.399 | 5.192 | 0.6216 | 4.098 | 1.115 |
| stoichiometry + space group | Raman | 352 | 351 | 1.217 | 0.9866 | 1.337 | 0.1989 | 0.1291 | 0.1449 | 0.03644 | 0.3153 | 0.804 | 0.809 | 0.9765 | 2.001 | 7.317 | 6.249 | 9.454 | 0.0262 | 0.02574 | 0.03769 | 0.01226 | 0.01062 | 0.01894 | 1.354 | 5.889 | 1.782 | 3.054 | 2.452 | 12.01 | 0.903 | 3.956 | 1.061 |
| stoichiometry + signal | Raman | 352 | 344 | 1.184 | 1.049 | 1.329 | 0.1108 | 0.1453 | 0.07955 | 0.05527 | 0.1278 | 0.8097 | 0.9733 | 1.367 | 2.421 | 13.05 | 11.71 | 16.95 | 0.03351 | 0.03544 | 0.0576 | 0.0225 | 0.02009 | 0.03616 | 1.605 | 5.389 | 1.353 | 2.401 | 1.814 | 7.765 | 0.7413 | 3.934 | 1.081 |
| stoichiometry + signal + space group | Raman | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry | INS | 352 | 351 | 0.9701 | 0.8202 | 1.075 | 0.2756 | 0.07754 | 0.2216 | 0.02341 | 0.2102 | 0.9545 | 0.5359 | 0.7273 | 1.467 | 15.29 | 14.19 | 16.95 | 0.0178 | 0.02448 | 0.0456 | 0.03593 | 0.0325 | 0.04441 | 1.391 | 3.654 | 0.9473 | 1.779 | 1.104 | 2.253 | 0.7965 | 3.707 | 1.129 |
| stoichiometry + space group | INS | 352 | 351 | 0.9807 | 0.8146 | 1.053 | 0.5057 | 0.09319 | 0.392 | 0.02316 | 0.4517 | 0.9659 | 0.4788 | 0.5584 | 0.9437 | 7.203 | 7.193 | 6.844 | 0.01226 | 0.01507 | 0.01991 | 0.01521 | 0.01611 | 0.01464 | 1.328 | 4.538 | 0.971 | 1.802 | 1.151 | 2.768 | 0.8776 | 3.744 | 1.165 |
| stoichiometry + signal | INS | 352 | 352 | 0.9962 | 0.78 | 1.083 | 0.3153 | 0.06384 | 0.267 | 0.02347 | 0.2415 | 0.9716 | 0.5403 | 0.6865 | 1.576 | 13.79 | 13.51 | 15.66 | 0.01942 | 0.024 | 0.07201 | 0.03122 | 0.03038 | 0.04161 | 1.105 | 3.844 | 0.9976 | 1.84 | 1.172 | 2.528 | 0.8249 | 3.463 | 1.084 |
| stoichiometry + signal + space group | INS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry | UV-Vis | 352 | 350 | 1.11 | 0.9406 | 1.228 | 0.1818 | 0.1021 | 0.1364 | 0.02471 | 0.1705 | 0.9403 | 0.721 | 0.9944 | 2.283 | 13.99 | 13.01 | 18.85 | 0.02541 | 0.02971 | 0.08148 | 0.0279 | 0.02678 | 0.04606 | 1.056 | 4.873 | 1.03 | 1.899 | 1.271 | 3.597 | 0.709 | 3.667 | 1.103 |
| stoichiometry + space group | UV-Vis | 352 | 351 | 1.046 | 0.852 | 1.15 | 0.3523 | 0.115 | 0.2784 | 0.04135 | 0.3778 | 0.9233 | 0.5573 | 0.7058 | 1.359 | 6.983 | 6.025 | 7.268 | 0.01481 | 0.01722 | 0.03758 | 0.01253 | 0.0107 | 0.01425 | 1.058 | 5.222 | 1.454 | 2.569 | 1.873 | 6.888 | 0.8913 | 3.598 | 1.072 |
| stoichiometry + signal | UV-Vis | 352 | 351 | 1.178 | 0.9214 | 1.282 | 0.1989 | 0.1131 | 0.1506 | 0.02871 | 0.1903 | 0.9375 | 0.7054 | 0.973 | 2.163 | 15.27 | 14.13 | 17.43 | 0.02303 | 0.02815 | 0.08118 | 0.03244 | 0.03037 | 0.04361 | 1.107 | 5.552 | 1.22 | 2.195 | 1.546 | 4.812 | 0.7842 | 3.707 | 1.103 |
| stoichiometry + signal + space group | UV-Vis | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry | eDOS | 352 | 352 | 1.334 | 1.001 | 1.41 | 0.2386 | 0.0837 | 0.1903 | 0.02033 | 0.2358 | 0.9602 | 0.7469 | 1.006 | 1.718 | 13.2 | 11.24 | 15.52 | 0.0298 | 0.03428 | 0.05913 | 0.02771 | 0.0239 | 0.03831 | 1.437 | 5.68 | 1.158 | 2.173 | 1.359 | 3.222 | 0.8155 | 4.144 | 1.179 |
| stoichiometry + space group | eDOS | 352 | 351 | 1.365 | 0.9409 | 1.434 | 0.4574 | 0.09336 | 0.3608 | 0.03194 | 0.5028 | 0.9347 | 0.6472 | 0.7465 | 1.246 | 7.624 | 6.704 | 7.706 | 0.03058 | 0.02795 | 0.037 | 0.01472 | 0.01414 | 0.01551 | 1.517 | 6.149 | 1.238 | 2.277 | 1.486 | 4.068 | 0.8995 | 4.062 | 1.18 |
| stoichiometry + signal | eDOS | 352 | 352 | 1.333 | 0.9791 | 1.414 | 0.233 | 0.08624 | 0.1875 | 0.01349 | 0.2159 | 0.9716 | 0.7071 | 0.9025 | 1.744 | 14.72 | 13.82 | 15.24 | 0.02836 | 0.03848 | 0.05887 | 0.03194 | 0.02968 | 0.04031 | 1.317 | 5.66 | 1.204 | 2.235 | 1.431 | 3.543 | 0.8281 | 4.075 | 1.159 |
| stoichiometry + signal + space group | eDOS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry | NQR | 352 | 352 | 2.221 | 1.398 | 2.269 | 0.1619 | 0.1887 | 0.08239 | 0.01939 | 0.108 | 0.9915 | 0.7708 | 1.073 | 2.239 | 15.24 | 13.31 | 16.13 | 0.04423 | 0.05167 | 0.08926 | 0.02885 | 0.02464 | 0.04139 | 2.466 | 13.87 | 1.049 | 1.963 | 1.215 | 2.131 | 0.7983 | 4.728 | 1.228 |
| stoichiometry + space group | NQR | 352 | 351 | 1.544 | 1.225 | 1.598 | 0.3182 | 0.1367 | 0.2159 | 0.04187 | 0.3097 | 0.983 | 0.6344 | 0.8821 | 1.866 | 9.913 | 8.939 | 8.899 | 0.02678 | 0.03552 | 0.07263 | 0.0179 | 0.01807 | 0.0162 | 2.58 | 8.324 | 0.9335 | 1.753 | 1.084 | 2.02 | 0.8309 | 4.622 | 1.238 |
| stoichiometry + signal | NQR | 352 | 351 | 1.634 | 1.057 | 1.687 | 0.2528 | 0.1045 | 0.2102 | 0.05888 | 0.2102 | 0.9744 | 0.6421 | 0.8724 | 1.651 | 12.9 | 10.04 | 13.87 | 0.03145 | 0.04035 | 0.06111 | 0.02317 | 0.01709 | 0.02788 | 1.343 | 7.938 | 0.9974 | 1.874 | 1.168 | 2.183 | 0.8436 | 3.934 | 1.181 |
| stoichiometry + signal + space group | NQR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |

### EXP2 metrics: Qwen3-VL-8B-Instruct-unsloth-bnb-4bit, vision model, signal as an image

| information configuration | modality | counts.n_test | counts.by_status.scored | ccRMSD.value | ccRMSD.mean | PDD.root_mean_square | RMSE.AtomGen.match_rate_test_set | RMSE.AtomGen.mean_cartesian_rms_angstrom | RMSE.strict.match_rate_test_set | RMSE.strict.mean_cartesian_rms_angstrom | space_group.match_rate_test_set | composition.match_rate_test_set | MAE.average_mae.a | MAE.average_mae.b | MAE.average_mae.c | MAE.average_mae.alpha | MAE.average_mae.beta | MAE.average_mae.gamma | KLD.a | KLD.b | KLD.c | KLD.alpha | KLD.beta | KLD.gamma | density.mean | volume_per_atom.mean | aligned.aligned_rmse.mean | aligned.chamfer.mean | aligned.hausdorff.mean | aligned.sinkhorn.mean | aligned.matched_fraction.mean | XRD.wasserstein.mean | XRD.rwp.mean |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| stoichiometry + signal | XRD | 352 | 351 | 1.018 | 0.8637 | 1.107 | 0.2812 | 0.09372 | 0.2216 | 0.02539 | 0.2926 | 0.9773 | 0.6652 | 0.8245 | 1.335 | 11.77 | 9.131 | 12.15 | 0.02711 | 0.02937 | 0.04396 | 0.02291 | 0.01719 | 0.02571 | 1.357 | 4.098 | 1.241 | 2.282 | 1.475 | 3.535 | 0.8879 | 3.911 | 1.167 |
| stoichiometry + signal + space group | XRD | 352 | 350 | 1.085 | 0.8953 | 1.168 | 0.4375 | 0.1118 | 0.3267 | 0.02975 | 0.4773 | 0.9517 | 0.5704 | 0.6467 | 1.405 | 7.186 | 5.574 | 7.299 | 0.0223 | 0.02076 | 0.05795 | 0.0136 | 0.0119 | 0.0164 | 1.904 | 4.818 | 1.245 | 2.264 | 1.533 | 3.88 | 0.9338 | 3.798 | 1.135 |
| stoichiometry + signal | STEM | 352 | 352 | 1.029 | 0.6979 | 1.076 | 0.892 | 0.08991 | 0.8324 | 0.08381 | 0.6676 | 0.983 | 0.2052 | 0.2308 | 0.3795 | 0 | 0 | 1.98 | 0.005399 | 0.005813 | 0.0006992 | 0 | 0 | 0.002034 | 0.1901 | 6.622 | 0.446 | 0.8538 | 0.5135 | 1.267 | 0.9851 | 3.041 | 0.2392 |
| stoichiometry + signal + space group | STEM | 352 | 352 | 0.6584 | 0.475 | 0.6871 | 0.9773 | 0.04591 | 0.9659 | 0.04485 | 0.8864 | 0.9972 | 0.161 | 0.1749 | 0.2256 | 0 | 0 | 0.4237 | 0.002324 | 0.002744 | 0.0002641 | 0 | 0 | 6.386e-05 | 0.1429 | 5.037 | 0.2799 | 0.531 | 0.3273 | 0.821 | 0.9966 | 1.941 | 0.1671 |
| stoichiometry + signal | IR | 352 | 352 | 1.062 | 0.8435 | 1.17 | 0.2472 | 0.09527 | 0.1989 | 0.03322 | 0.2585 | 0.9432 | 0.5302 | 0.7187 | 1.766 | 11.62 | 10.96 | 15.12 | 0.01937 | 0.0284 | 0.04796 | 0.02274 | 0.02243 | 0.03738 | 1.046 | 4.635 | 1.44 | 2.495 | 1.782 | 4.737 | 0.8596 | 3.592 | 1.07 |
| stoichiometry + signal + space group | IR | 352 | 352 | 0.9508 | 0.7693 | 1.052 | 0.3778 | 0.106 | 0.304 | 0.03813 | 0.4261 | 0.9261 | 0.4557 | 0.5138 | 1.189 | 6.46 | 5.945 | 7.717 | 0.01277 | 0.01256 | 0.02562 | 0.01129 | 0.01055 | 0.01639 | 0.9999 | 4.093 | 1.534 | 2.647 | 1.928 | 5.639 | 0.9312 | 3.602 | 1.045 |
| stoichiometry + signal | Raman | 352 | 352 | 1.025 | 0.8795 | 1.169 | 0.1477 | 0.1425 | 0.1136 | 0.06754 | 0.179 | 0.8466 | 0.7803 | 0.9903 | 2.242 | 9.378 | 8.215 | 13.13 | 0.02535 | 0.02312 | 0.05859 | 0.01498 | 0.01302 | 0.02695 | 0.9254 | 4.645 | 1.612 | 2.829 | 2.141 | 10.4 | 0.8403 | 4.097 | 1.07 |
| stoichiometry + signal + space group | Raman | 352 | 351 | 0.9982 | 0.8323 | 1.136 | 0.196 | 0.1141 | 0.1534 | 0.0406 | 0.2841 | 0.8352 | 0.64 | 0.7964 | 1.788 | 6.4 | 5.959 | 7.568 | 0.01599 | 0.01639 | 0.0334 | 0.01003 | 0.009824 | 0.01398 | 0.9252 | 4.938 | 1.7 | 2.983 | 2.302 | 11.5 | 0.9029 | 3.908 | 1.059 |
| stoichiometry + signal | INS | 352 | 352 | 0.9655 | 0.8369 | 1.048 | 0.2727 | 0.0794 | 0.2273 | 0.02441 | 0.233 | 0.9574 | 0.4861 | 0.6942 | 1.232 | 14.23 | 13.12 | 17.06 | 0.01389 | 0.0217 | 0.03818 | 0.03421 | 0.02962 | 0.04349 | 1.232 | 4.01 | 1.085 | 2.038 | 1.259 | 2.667 | 0.8242 | 4.007 | 1.157 |
| stoichiometry + signal + space group | INS | 352 | 352 | 0.8105 | 0.6789 | 0.881 | 0.5682 | 0.08104 | 0.4631 | 0.02279 | 0.517 | 0.9403 | 0.364 | 0.4786 | 0.8338 | 7.913 | 6.912 | 6.262 | 0.009292 | 0.01379 | 0.02026 | 0.01823 | 0.01602 | 0.01266 | 1.133 | 3.326 | 1.095 | 2.037 | 1.316 | 3.483 | 0.9297 | 3.331 | 1.102 |
| stoichiometry + signal | UV-Vis | 352 | 352 | 0.9586 | 0.7796 | 1.092 | 0.2017 | 0.08779 | 0.1676 | 0.03055 | 0.196 | 0.9375 | 0.7109 | 0.9234 | 2.094 | 12.75 | 11.22 | 16.23 | 0.02472 | 0.02905 | 0.07629 | 0.02609 | 0.02249 | 0.039 | 0.9829 | 3.967 | 1.332 | 2.39 | 1.726 | 5.762 | 0.8421 | 3.528 | 1.084 |
| stoichiometry + signal + space group | UV-Vis | 352 | 349 | 1.084 | 0.8783 | 1.179 | 0.304 | 0.1755 | 0.1932 | 0.04431 | 0.358 | 0.9347 | 0.5766 | 0.7876 | 1.539 | 8.271 | 6.67 | 7.476 | 0.01845 | 0.02461 | 0.05424 | 0.01438 | 0.0121 | 0.01511 | 1.642 | 4.617 | 1.489 | 2.657 | 1.923 | 7.06 | 0.902 | 3.69 | 1.1 |
| stoichiometry + signal | eDOS | 352 | 352 | 1.283 | 0.9627 | 1.359 | 0.267 | 0.0792 | 0.2244 | 0.02179 | 0.2415 | 0.9489 | 0.7289 | 0.8364 | 1.862 | 13.7 | 13.74 | 15.66 | 0.03082 | 0.0291 | 0.07678 | 0.03126 | 0.03059 | 0.04006 | 1.53 | 5.452 | 1.229 | 2.269 | 1.46 | 3.657 | 0.8359 | 4.31 | 1.18 |
| stoichiometry + signal + space group | eDOS | 352 | 348 | 1.094 | 0.8239 | 1.176 | 0.4545 | 0.09536 | 0.3665 | 0.03476 | 0.4943 | 0.9489 | 0.5773 | 0.6524 | 1.117 | 6.814 | 6.011 | 7.312 | 0.02232 | 0.02325 | 0.03318 | 0.01234 | 0.01232 | 0.01595 | 1.386 | 5.073 | 1.332 | 2.422 | 1.629 | 4.607 | 0.9335 | 3.88 | 1.131 |
| stoichiometry + signal | NQR | 352 | 352 | 1.37 | 0.9532 | 1.442 | 0.2386 | 0.1061 | 0.1733 | 0.0311 | 0.2017 | 0.9659 | 0.5968 | 0.8465 | 1.825 | 12.23 | 10.01 | 11.55 | 0.02923 | 0.03504 | 0.06287 | 0.02091 | 0.01725 | 0.02445 | 1.435 | 6.305 | 0.9784 | 1.844 | 1.145 | 2.112 | 0.8434 | 4.068 | 1.201 |
| stoichiometry + signal + space group | NQR | 352 | 350 | 1.4 | 0.8984 | 1.454 | 0.554 | 0.1215 | 0.3949 | 0.04444 | 0.4915 | 0.9574 | 0.5033 | 0.5414 | 1.228 | 8.624 | 7.197 | 5.973 | 0.02528 | 0.02048 | 0.04146 | 0.01687 | 0.01437 | 0.01293 | 1.201 | 6.663 | 1.092 | 2.036 | 1.307 | 2.677 | 0.9406 | 3.565 | 1.136 |

### EXP2 metrics: Meta-Llama-3.1-8B-Instruct-bnb-4bit, text model, signal as text

| information configuration | modality | counts.n_test | counts.by_status.scored | ccRMSD.value | ccRMSD.mean | PDD.root_mean_square | RMSE.AtomGen.match_rate_test_set | RMSE.AtomGen.mean_cartesian_rms_angstrom | RMSE.strict.match_rate_test_set | RMSE.strict.mean_cartesian_rms_angstrom | space_group.match_rate_test_set | composition.match_rate_test_set | MAE.average_mae.a | MAE.average_mae.b | MAE.average_mae.c | MAE.average_mae.alpha | MAE.average_mae.beta | MAE.average_mae.gamma | KLD.a | KLD.b | KLD.c | KLD.alpha | KLD.beta | KLD.gamma | density.mean | volume_per_atom.mean | aligned.aligned_rmse.mean | aligned.chamfer.mean | aligned.hausdorff.mean | aligned.sinkhorn.mean | aligned.matched_fraction.mean | XRD.wasserstein.mean | XRD.rwp.mean |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| stoichiometry | XRD | 352 | 352 | 1.279 | 1.102 | 1.392 | 0.2131 | 0.1195 | 0.1506 | 0.01587 | 0.196 | 0.9631 | 0.7017 | 1.065 | 2.019 | 12.32 | 10.13 | 12.25 | 0.027 | 0.03787 | 0.08385 | 0.02742 | 0.02249 | 0.02665 | 2.377 | 5.152 | 1.159 | 2.136 | 1.381 | 3.019 | 0.8402 | 4.394 | 1.202 |
| stoichiometry + space group | XRD | 352 | 352 | 1.257 | 1.049 | 1.356 | 0.446 | 0.128 | 0.304 | 0.02972 | 0.4403 | 0.9716 | 0.5756 | 0.7258 | 1.374 | 6.766 | 5.854 | 6.087 | 0.01982 | 0.02271 | 0.052 | 0.01357 | 0.01298 | 0.0135 | 1.693 | 6.097 | 1.096 | 2.007 | 1.318 | 2.976 | 0.8533 | 3.973 | 1.178 |
| stoichiometry + signal | XRD | 352 | 350 | 1.346 | 1.159 | 1.46 | 0.2102 | 0.1265 | 0.1449 | 0.01147 | 0.2102 | 0.892 | 0.6963 | 0.9637 | 1.725 | 12.45 | 10.65 | 13.4 | 0.02522 | 0.0333 | 0.0762 | 0.02579 | 0.02414 | 0.03018 | 2.613 | 5.479 | 1.188 | 2.188 | 1.398 | 3.076 | 0.8327 | 4.566 | 1.161 |
| stoichiometry + signal + space group | XRD | 352 | 351 | 1.168 | 0.9221 | 1.25 | 0.4744 | 0.108 | 0.3636 | 0.02781 | 0.5 | 0.946 | 0.5048 | 0.5576 | 1.08 | 6.163 | 4.764 | 5.634 | 0.01749 | 0.0156 | 0.04196 | 0.01363 | 0.0104 | 0.01253 | 1.739 | 5.358 | 1.188 | 2.148 | 1.444 | 3.592 | 0.914 | 3.636 | 1.098 |
| stoichiometry | STEM | 352 | 352 | 1.402 | 0.9794 | 1.448 | 0.7159 | 0.0956 | 0.6619 | 0.08906 | 0.5142 | 0.9801 | 0.2481 | 0.2872 | 0.5481 | 0 | 0 | 7.185 | 0.005623 | 0.006885 | 0.001494 | 0 | 0 | 0.008339 | 0.265 | 9.574 | 0.5107 | 0.9766 | 0.5941 | 1.324 | 0.9799 | 3.338 | 0.2984 |
| stoichiometry + space group | STEM | 352 | 352 | 0.9322 | 0.5712 | 0.9598 | 0.9716 | 0.05119 | 0.9432 | 0.04891 | 0.8892 | 0.9972 | 0.1894 | 0.1838 | 0.267 | 0 | 0 | 0.6615 | 0.005685 | 0.003848 | 0.0003954 | 0 | 0 | 0.000397 | 0.1785 | 6.19 | 0.3502 | 0.6653 | 0.4084 | 1.043 | 0.9948 | 2.15 | 0.1894 |
| stoichiometry + signal | STEM | 352 | 352 | 1.042 | 0.6618 | 1.086 | 0.9119 | 0.08738 | 0.8722 | 0.08802 | 0.6705 | 0.983 | 0.1553 | 0.1929 | 0.4257 | 0 | 0 | 1.387 | 0.004253 | 0.004662 | 0.0009092 | 0 | 0 | 0.001172 | 0.1408 | 6.65 | 0.4063 | 0.7859 | 0.4622 | 1.135 | 0.9858 | 2.821 | 0.2474 |
| stoichiometry + signal + space group | STEM | 352 | 352 | 0.8152 | 0.4462 | 0.8482 | 0.9602 | 0.04823 | 0.9403 | 0.04713 | 0.8693 | 0.9943 | 0.1359 | 0.1616 | 0.2481 | 0 | 0 | 0.7976 | 0.003371 | 0.004092 | 0.0004052 | 0 | 0 | 0.0005579 | 0.1145 | 4.632 | 0.3397 | 0.647 | 0.3948 | 1.019 | 0.9986 | 1.665 | 0.1696 |
| stoichiometry | IR | 352 | 352 | 5.737 | 1.12 | 5.759 | 0.2614 | 0.09595 | 0.2159 | 0.03128 | 0.2784 | 0.9176 | 0.8003 | 0.8729 | 1.785 | 11.91 | 11.1 | 15.33 | 0.06267 | 0.05814 | 0.05887 | 0.02461 | 0.02173 | 0.03809 | 1.058 | 176 | 1.466 | 2.54 | 1.847 | 4.951 | 0.8683 | 3.734 | 1.071 |
| stoichiometry + space group | IR | 352 | 350 | 1.055 | 0.8569 | 1.174 | 0.3892 | 0.1325 | 0.2812 | 0.03349 | 0.4034 | 0.9062 | 0.4472 | 0.4807 | 1.271 | 6.626 | 5.455 | 7.243 | 0.01255 | 0.0108 | 0.02945 | 0.01229 | 0.01034 | 0.01584 | 1.022 | 4.846 | 1.383 | 2.443 | 1.72 | 4.644 | 0.9004 | 3.631 | 1.044 |
| stoichiometry + signal | IR | 352 | 350 | 1.027 | 0.8494 | 1.138 | 0.25 | 0.1063 | 0.196 | 0.02667 | 0.2869 | 0.9318 | 0.571 | 0.6208 | 1.76 | 12.51 | 11.86 | 15.76 | 0.01904 | 0.0176 | 0.04553 | 0.02597 | 0.02401 | 0.04068 | 1.087 | 4.539 | 1.482 | 2.582 | 1.828 | 4.81 | 0.8632 | 3.622 | 1.063 |
| stoichiometry + signal + space group | IR | 352 | 347 | 0.9458 | 0.7761 | 1.059 | 0.4034 | 0.08657 | 0.3324 | 0.02953 | 0.4773 | 0.8892 | 0.4641 | 0.5507 | 1.156 | 6.18 | 5.724 | 7.737 | 0.01306 | 0.01512 | 0.02632 | 0.01203 | 0.01078 | 0.01828 | 1.065 | 4.443 | 1.461 | 2.562 | 1.854 | 5.422 | 0.9319 | 3.515 | 1.062 |
| stoichiometry | Raman | 352 | 348 | 1.513 | 1.35 | 1.703 | 0.06818 | 0.1779 | 0.04261 | 0.05279 | 0.0767 | 0.6903 | 0.9742 | 1.475 | 3.728 | 12.87 | 12.34 | 16.01 | 0.03359 | 0.04034 | 0.07753 | 0.02476 | 0.02316 | 0.03545 | 1.876 | 7.47 | 1.073 | 1.934 | 1.389 | 4.753 | 0.6005 | 4.037 | 1.099 |
| stoichiometry + space group | Raman | 352 | 347 | 1.53 | 1.242 | 1.654 | 0.1506 | 0.1551 | 0.09659 | 0.04037 | 0.2273 | 0.6619 | 0.7073 | 0.8704 | 2.146 | 6.839 | 5.439 | 7.75 | 0.01884 | 0.01873 | 0.03755 | 0.0114 | 0.009216 | 0.01469 | 1.092 | 8.405 | 1.46 | 2.597 | 1.954 | 8.29 | 0.7899 | 4.573 | 1.065 |
| stoichiometry + signal | Raman | 352 | 351 | 1.339 | 1.179 | 1.521 | 0.09659 | 0.1297 | 0.07386 | 0.04224 | 0.09091 | 0.6335 | 1.027 | 1.404 | 2.771 | 11.6 | 9.43 | 15.52 | 0.0339 | 0.03607 | 0.07349 | 0.02071 | 0.01594 | 0.03225 | 1.333 | 6.663 | 1.194 | 2.122 | 1.597 | 5.661 | 0.6549 | 4.477 | 1.104 |
| stoichiometry + signal + space group | Raman | 352 | 347 | 1.338 | 1.189 | 1.521 | 0.108 | 0.1726 | 0.06818 | 0.06747 | 0.179 | 0.6364 | 0.8087 | 1.171 | 2.824 | 8.988 | 8.023 | 10.21 | 0.02682 | 0.02504 | 0.05632 | 0.01673 | 0.01548 | 0.02126 | 1.368 | 6.638 | 1.179 | 2.135 | 1.531 | 5.369 | 0.6707 | 4.1 | 1.111 |
| stoichiometry | INS | 352 | 351 | 0.9867 | 0.8318 | 1.091 | 0.3011 | 0.07276 | 0.2528 | 0.02498 | 0.25 | 0.9716 | 0.586 | 0.7405 | 1.301 | 14 | 12.87 | 15.15 | 0.02101 | 0.02707 | 0.04414 | 0.03204 | 0.02758 | 0.03836 | 1.258 | 3.684 | 0.9832 | 1.842 | 1.167 | 2.653 | 0.828 | 3.632 | 1.122 |
| stoichiometry + space group | INS | 352 | 352 | 1.213 | 0.9178 | 1.27 | 0.5625 | 0.07231 | 0.4688 | 0.02059 | 0.5341 | 0.8977 | 0.4986 | 0.5453 | 0.8455 | 6.397 | 6.404 | 5.707 | 0.0142 | 0.01403 | 0.0218 | 0.01422 | 0.0146 | 0.01344 | 1.48 | 5.911 | 1.057 | 1.962 | 1.281 | 3.46 | 0.9326 | 3.7 | 1.101 |
| stoichiometry + signal | INS | 352 | 352 | 1.035 | 0.8759 | 1.134 | 0.2983 | 0.06703 | 0.2472 | 0.01131 | 0.2528 | 0.9773 | 0.558 | 0.7001 | 1.309 | 13.47 | 12.67 | 14.61 | 0.01869 | 0.02632 | 0.04202 | 0.02865 | 0.02702 | 0.03846 | 1.492 | 4.405 | 1.098 | 2.055 | 1.295 | 2.947 | 0.857 | 3.853 | 1.135 |
| stoichiometry + signal + space group | INS | 352 | 352 | 0.9041 | 0.7214 | 0.9827 | 0.5625 | 0.06372 | 0.4801 | 0.02522 | 0.5341 | 0.929 | 0.4058 | 0.4604 | 0.9129 | 6.838 | 6.956 | 5.486 | 0.01109 | 0.01261 | 0.02375 | 0.01522 | 0.01589 | 0.0126 | 1.255 | 3.798 | 1.093 | 2.024 | 1.311 | 3.601 | 0.9458 | 3.372 | 1.087 |
| stoichiometry | UV-Vis | 352 | 351 | 1.148 | 0.9086 | 1.27 | 0.2102 | 0.08355 | 0.1818 | 0.0323 | 0.1932 | 0.929 | 0.7238 | 0.9243 | 2.117 | 13.75 | 12.82 | 18.2 | 0.02554 | 0.02973 | 0.08304 | 0.03056 | 0.0278 | 0.04582 | 0.9895 | 4.987 | 1.245 | 2.244 | 1.57 | 5.092 | 0.799 | 3.632 | 1.048 |
| stoichiometry + space group | UV-Vis | 352 | 345 | 1.103 | 0.8748 | 1.2 | 0.392 | 0.1078 | 0.3068 | 0.02492 | 0.4489 | 0.9006 | 0.5612 | 0.6517 | 1.351 | 6.037 | 5.832 | 7.619 | 0.01511 | 0.01619 | 0.03723 | 0.01138 | 0.01089 | 0.01606 | 1.186 | 4.98 | 1.381 | 2.437 | 1.796 | 6.751 | 0.9177 | 3.531 | 1.034 |
| stoichiometry + signal | UV-Vis | 352 | 351 | 1.025 | 0.8363 | 1.143 | 0.2188 | 0.1041 | 0.1733 | 0.03388 | 0.1903 | 0.9062 | 0.6328 | 0.8296 | 2.001 | 14.84 | 14.35 | 18.02 | 0.0197 | 0.02455 | 0.07918 | 0.03332 | 0.03138 | 0.04504 | 1.028 | 4.316 | 1.266 | 2.302 | 1.621 | 5.328 | 0.8267 | 3.608 | 1.044 |
| stoichiometry + signal + space group | UV-Vis | 352 | 351 | 1.054 | 0.8347 | 1.159 | 0.4006 | 0.1109 | 0.3153 | 0.03284 | 0.4773 | 0.8949 | 0.5137 | 0.7061 | 1.283 | 6.974 | 6.177 | 7.254 | 0.01381 | 0.01979 | 0.03611 | 0.01384 | 0.01215 | 0.01549 | 0.9843 | 5.058 | 1.367 | 2.446 | 1.752 | 6.275 | 0.8984 | 3.566 | 1.013 |
| stoichiometry | eDOS | 352 | 351 | 1.299 | 1 | 1.395 | 0.2443 | 0.1146 | 0.1818 | 0.01703 | 0.2301 | 0.9773 | 0.7278 | 0.9535 | 1.623 | 13.15 | 11.51 | 13.79 | 0.02832 | 0.03281 | 0.05519 | 0.02858 | 0.02463 | 0.03354 | 1.399 | 5.425 | 1.174 | 2.187 | 1.376 | 3.098 | 0.8113 | 4.05 | 1.169 |
| stoichiometry + space group | eDOS | 352 | 351 | 1.413 | 0.9901 | 1.478 | 0.446 | 0.1073 | 0.3352 | 0.03026 | 0.4972 | 0.9403 | 0.6029 | 0.7174 | 1.246 | 7.669 | 5.907 | 7.763 | 0.02892 | 0.02557 | 0.0374 | 0.01499 | 0.01304 | 0.01689 | 1.668 | 6.604 | 1.206 | 2.211 | 1.46 | 3.669 | 0.8743 | 3.946 | 1.159 |
| stoichiometry + signal | eDOS | 352 | 349 | 1.289 | 0.9823 | 1.394 | 0.2301 | 0.08303 | 0.179 | 0.01207 | 0.2102 | 0.9403 | 0.6833 | 0.8961 | 1.744 | 16.09 | 14.34 | 16.94 | 0.0271 | 0.03387 | 0.05578 | 0.03466 | 0.03007 | 0.04261 | 1.49 | 5.081 | 1.226 | 2.291 | 1.436 | 3.083 | 0.8099 | 4.086 | 1.158 |
| stoichiometry + signal + space group | eDOS | 352 | 350 | 1.267 | 0.951 | 1.341 | 0.4318 | 0.08957 | 0.3352 | 0.02897 | 0.4631 | 0.929 | 0.6028 | 0.6874 | 1.215 | 6.521 | 5.946 | 7.127 | 0.02518 | 0.02174 | 0.03818 | 0.01265 | 0.01333 | 0.0163 | 1.654 | 5.598 | 1.254 | 2.289 | 1.551 | 4.267 | 0.9165 | 4.025 | 1.142 |
| stoichiometry | NQR | 352 | 347 | 1.588 | 1.1 | 1.664 | 0.2216 | 0.1118 | 0.1676 | 0.03991 | 0.1989 | 0.9659 | 0.6115 | 0.8627 | 1.954 | 13.67 | 10.82 | 16 | 0.029 | 0.03461 | 0.08174 | 0.02517 | 0.01948 | 0.03897 | 1.549 | 7.598 | 0.9589 | 1.803 | 1.121 | 2.06 | 0.8245 | 4.368 | 1.185 |
| stoichiometry + space group | NQR | 352 | 351 | 1.887 | 1.385 | 1.943 | 0.2898 | 0.1525 | 0.179 | 0.02933 | 0.2472 | 0.9631 | 0.8349 | 1.039 | 1.791 | 8.975 | 6.962 | 8.002 | 0.03609 | 0.03653 | 0.05911 | 0.01548 | 0.01283 | 0.01492 | 3.113 | 9.869 | 0.9663 | 1.828 | 1.125 | 2.123 | 0.827 | 5.147 | 1.218 |
| stoichiometry + signal | NQR | 352 | 350 | 1.653 | 1.051 | 1.705 | 0.2983 | 0.114 | 0.2216 | 0.04 | 0.2642 | 0.9574 | 0.6377 | 0.7815 | 1.688 | 11.54 | 9.333 | 13.66 | 0.03298 | 0.03675 | 0.06204 | 0.01928 | 0.0148 | 0.02724 | 1.356 | 8.016 | 0.9673 | 1.817 | 1.136 | 2.256 | 0.8819 | 3.909 | 1.15 |
| stoichiometry + signal + space group | NQR | 352 | 348 | 1.439 | 0.9463 | 1.501 | 0.5256 | 0.09057 | 0.4205 | 0.03943 | 0.5085 | 0.9347 | 0.4728 | 0.5833 | 1.173 | 8.548 | 7.144 | 7.525 | 0.02107 | 0.02143 | 0.04532 | 0.01703 | 0.01476 | 0.01846 | 1.426 | 6.711 | 0.9973 | 1.872 | 1.194 | 2.49 | 0.934 | 3.612 | 1.136 |

### EXP2 metrics: Llama-3.2-11B-Vision-Instruct-unsloth-bnb-4bit, vision model, signal as text

| information configuration | modality | counts.n_test | counts.by_status.scored | ccRMSD.value | ccRMSD.mean | PDD.root_mean_square | RMSE.AtomGen.match_rate_test_set | RMSE.AtomGen.mean_cartesian_rms_angstrom | RMSE.strict.match_rate_test_set | RMSE.strict.mean_cartesian_rms_angstrom | space_group.match_rate_test_set | composition.match_rate_test_set | MAE.average_mae.a | MAE.average_mae.b | MAE.average_mae.c | MAE.average_mae.alpha | MAE.average_mae.beta | MAE.average_mae.gamma | KLD.a | KLD.b | KLD.c | KLD.alpha | KLD.beta | KLD.gamma | density.mean | volume_per_atom.mean | aligned.aligned_rmse.mean | aligned.chamfer.mean | aligned.hausdorff.mean | aligned.sinkhorn.mean | aligned.matched_fraction.mean | XRD.wasserstein.mean | XRD.rwp.mean |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| stoichiometry | XRD | 352 | 352 | 1.305 | 1.119 | 1.421 | 0.1847 | 0.1406 | 0.1193 | 0.01235 | 0.1761 | 0.983 | 0.7291 | 1.079 | 2.097 | 12.7 | 10.48 | 12.9 | 0.02858 | 0.03802 | 0.08451 | 0.02781 | 0.02268 | 0.02877 | 2.099 | 5.282 | 1.158 | 2.124 | 1.38 | 3.036 | 0.837 | 4.332 | 1.204 |
| stoichiometry + space group | XRD | 352 | 347 | 1.348 | 0.977 | 1.423 | 0.4375 | 0.1114 | 0.3267 | 0.02935 | 0.4773 | 0.929 | 0.5739 | 0.6282 | 1.37 | 7.538 | 6.062 | 7.376 | 0.01951 | 0.02061 | 0.04848 | 0.01648 | 0.01385 | 0.01655 | 1.563 | 5.961 | 1.311 | 2.367 | 1.614 | 4.237 | 0.9473 | 3.982 | 1.142 |
| stoichiometry + signal | XRD | 352 | 351 | 1.313 | 1.127 | 1.427 | 0.2074 | 0.1077 | 0.1477 | 0.007071 | 0.1932 | 0.8665 | 0.6882 | 0.986 | 1.793 | 13.39 | 10.88 | 13.87 | 0.02533 | 0.03259 | 0.06059 | 0.03065 | 0.02416 | 0.0306 | 2.369 | 5.38 | 1.188 | 2.192 | 1.415 | 2.979 | 0.8169 | 4.3 | 1.145 |
| stoichiometry + signal + space group | XRD | 352 | 349 | 1.198 | 0.9982 | 1.318 | 0.4261 | 0.09452 | 0.3352 | 0.02795 | 0.4176 | 0.9517 | 0.5697 | 0.7015 | 1.246 | 7.837 | 6.172 | 6.479 | 0.02175 | 0.02371 | 0.04573 | 0.01666 | 0.0137 | 0.01448 | 1.658 | 5.356 | 1.059 | 1.933 | 1.275 | 2.999 | 0.8685 | 3.738 | 1.15 |
| stoichiometry | STEM | 352 | 352 | 1.41 | 1.034 | 1.467 | 0.7159 | 0.1115 | 0.6477 | 0.1018 | 0.483 | 0.9688 | 0.3084 | 0.3168 | 0.6847 | 0 | 0 | 6.788 | 0.00942 | 0.009269 | 0.007206 | 0 | 0 | 0.00762 | 0.3611 | 9.913 | 0.5303 | 1.005 | 0.6263 | 1.465 | 0.9853 | 3.84 | 0.3269 |
| stoichiometry + space group | STEM | 352 | 352 | 1.765 | 0.71 | 1.788 | 0.9489 | 0.05413 | 0.8949 | 0.04425 | 0.875 | 0.9915 | 0.2519 | 0.2723 | 0.2808 | 0 | 0 | 0.8094 | 0.0112 | 0.01178 | 0.0004745 | 0 | 0 | 0.0005719 | 0.1906 | 13.16 | 0.3561 | 0.688 | 0.4081 | 1.032 | 0.9901 | 2.382 | 0.1949 |
| stoichiometry + signal | STEM | 352 | 351 | 0.9507 | 0.5837 | 0.9842 | 0.929 | 0.06994 | 0.9062 | 0.07143 | 0.7273 | 0.9858 | 0.1184 | 0.1683 | 0.3682 | 0 | 0 | 1.212 | 0.001529 | 0.003586 | 0.002591 | 0 | 0 | 0.001066 | 0.1573 | 5.826 | 0.3469 | 0.664 | 0.4087 | 1.028 | 0.9897 | 2.272 | 0.2075 |
| stoichiometry + signal + space group | STEM | 352 | 352 | 0.8617 | 0.4412 | 0.8967 | 0.9659 | 0.04554 | 0.9347 | 0.04358 | 0.8835 | 0.9972 | 0.1346 | 0.1762 | 0.2262 | 0 | 0 | 0.7474 | 0.003722 | 0.005863 | 0.0003674 | 0 | 0 | 0.0005657 | 0.1118 | 4.746 | 0.338 | 0.6428 | 0.4031 | 1.056 | 0.9979 | 1.807 | 0.1548 |
| stoichiometry | IR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | IR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | IR | 352 | 351 | 1.117 | 0.9317 | 1.274 | 0.2216 | 0.1641 | 0.1392 | 0.02911 | 0.2358 | 0.9716 | 0.6202 | 0.7523 | 2.187 | 13.61 | 12.53 | 17.48 | 0.02201 | 0.02146 | 0.06302 | 0.03151 | 0.02727 | 0.04327 | 0.9999 | 4.8 | 1.303 | 2.304 | 1.596 | 3.723 | 0.7873 | 3.826 | 1.127 |
| stoichiometry + signal + space group | IR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry | Raman | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | Raman | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | Raman | 352 | 348 | 1.155 | 1.003 | 1.317 | 0.1222 | 0.1093 | 0.09375 | 0.03266 | 0.1477 | 0.6364 | 0.8059 | 1.095 | 2.53 | 9.533 | 8.871 | 13.7 | 0.02434 | 0.02786 | 0.05089 | 0.01548 | 0.01447 | 0.03056 | 1.325 | 5.555 | 1.423 | 2.525 | 1.924 | 8.508 | 0.7961 | 4.195 | 1.076 |
| stoichiometry + signal + space group | Raman | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry | INS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | INS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | INS | 352 | 351 | 1.018 | 0.851 | 1.129 | 0.2926 | 0.06973 | 0.2386 | 0.01603 | 0.2528 | 0.9574 | 0.5837 | 0.6914 | 1.401 | 16.25 | 15.04 | 16.87 | 0.0218 | 0.02462 | 0.04452 | 0.0378 | 0.0335 | 0.04317 | 1.325 | 3.889 | 1.112 | 2.059 | 1.326 | 3.013 | 0.8499 | 3.694 | 1.107 |
| stoichiometry + signal + space group | INS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry | UV-Vis | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | UV-Vis | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | UV-Vis | 352 | 351 | 1.104 | 0.8994 | 1.229 | 0.1989 | 0.105 | 0.1449 | 0.02671 | 0.1733 | 0.892 | 0.7339 | 0.9397 | 2.193 | 15.04 | 14.24 | 17.44 | 0.02788 | 0.02934 | 0.08591 | 0.03127 | 0.03042 | 0.04395 | 1.493 | 4.682 | 1.353 | 2.423 | 1.746 | 5.746 | 0.836 | 3.76 | 1.1 |
| stoichiometry + signal + space group | UV-Vis | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry | eDOS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | eDOS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | eDOS | 352 | 343 | 1.367 | 1.025 | 1.446 | 0.2358 | 0.08688 | 0.1903 | 0.01633 | 0.2131 | 0.9176 | 0.6954 | 0.8999 | 1.724 | 15.33 | 13.45 | 16.48 | 0.02726 | 0.03367 | 0.06049 | 0.03366 | 0.03016 | 0.04386 | 1.666 | 5.614 | 1.185 | 2.222 | 1.385 | 3.142 | 0.8209 | 4.21 | 1.165 |
| stoichiometry + signal + space group | eDOS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry | NQR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | NQR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | NQR | 352 | 351 | 1.493 | 0.9694 | 1.554 | 0.2926 | 0.08059 | 0.2443 | 0.03703 | 0.2727 | 0.9602 | 0.638 | 0.8372 | 1.784 | 11.61 | 8.95 | 13.32 | 0.03058 | 0.04181 | 0.07262 | 0.02066 | 0.01516 | 0.02597 | 1.204 | 7.103 | 0.9753 | 1.811 | 1.159 | 2.344 | 0.8741 | 3.787 | 1.137 |
| stoichiometry + signal + space group | NQR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |

### EXP2 metrics: Llama-3.2-11B-Vision-Instruct-unsloth-bnb-4bit, vision model, signal as an image

| information configuration | modality | counts.n_test | counts.by_status.scored | ccRMSD.value | ccRMSD.mean | PDD.root_mean_square | RMSE.AtomGen.match_rate_test_set | RMSE.AtomGen.mean_cartesian_rms_angstrom | RMSE.strict.match_rate_test_set | RMSE.strict.mean_cartesian_rms_angstrom | space_group.match_rate_test_set | composition.match_rate_test_set | MAE.average_mae.a | MAE.average_mae.b | MAE.average_mae.c | MAE.average_mae.alpha | MAE.average_mae.beta | MAE.average_mae.gamma | KLD.a | KLD.b | KLD.c | KLD.alpha | KLD.beta | KLD.gamma | density.mean | volume_per_atom.mean | aligned.aligned_rmse.mean | aligned.chamfer.mean | aligned.hausdorff.mean | aligned.sinkhorn.mean | aligned.matched_fraction.mean | XRD.wasserstein.mean | XRD.rwp.mean |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| stoichiometry + signal | XRD | 352 | 350 | 1.25 | 1.028 | 1.333 | 0.2614 | 0.07063 | 0.2216 | 0.01553 | 0.267 | 0.9489 | 0.7809 | 0.7263 | 1.558 | 12.74 | 10.42 | 14.68 | 0.02901 | 0.02123 | 0.05164 | 0.02906 | 0.02116 | 0.03602 | 1.483 | 6.147 | 1.353 | 2.471 | 1.636 | 4.133 | 0.9183 | 4.245 | 1.165 |
| stoichiometry + signal + space group | XRD | 352 | 348 | 1.094 | 0.8818 | 1.206 | 0.4602 | 0.1085 | 0.3523 | 0.03395 | 0.4744 | 0.9631 | 0.5188 | 0.5626 | 1.022 | 6.685 | 5.455 | 6.586 | 0.01824 | 0.01604 | 0.02609 | 0.0152 | 0.01234 | 0.01564 | 1.405 | 4.901 | 1.282 | 2.332 | 1.569 | 4.048 | 0.9336 | 3.631 | 1.146 |
| stoichiometry + signal | STEM | 352 | 351 | 1.169 | 0.7684 | 1.207 | 0.8409 | 0.08044 | 0.7983 | 0.07698 | 0.6392 | 0.9915 | 0.201 | 0.2414 | 0.4386 | 0 | 0 | 3.785 | 0.00436 | 0.006155 | 0.0009885 | 0 | 0 | 0.004165 | 0.2229 | 7.394 | 0.4517 | 0.8659 | 0.5209 | 1.237 | 0.9886 | 3.046 | 0.2572 |
| stoichiometry + signal + space group | STEM | 352 | 352 | 0.7201 | 0.5459 | 0.7787 | 0.9545 | 0.05992 | 0.9062 | 0.05231 | 0.8608 | 0.983 | 0.1743 | 0.1843 | 0.2548 | 0 | 0 | 0.5011 | 0.002789 | 0.002547 | 0.0003724 | 0 | 0 | 0.0002324 | 0.1472 | 5.475 | 0.3847 | 0.7331 | 0.4498 | 1.137 | 0.9891 | 1.903 | 0.1847 |
| stoichiometry + signal | IR | 352 | 341 | 1.24 | 1.023 | 1.405 | 0.1705 | 0.1504 | 0.1023 | 0.01434 | 0.1932 | 0.8892 | 0.6081 | 0.7512 | 2.157 | 12.55 | 11.58 | 16.56 | 0.0202 | 0.0238 | 0.05542 | 0.02514 | 0.02241 | 0.04334 | 1.35 | 4.811 | 1.36 | 2.397 | 1.691 | 4.052 | 0.8052 | 3.889 | 1.117 |
| stoichiometry + signal + space group | IR | 352 | 350 | 1.104 | 0.8733 | 1.224 | 0.3494 | 0.09838 | 0.2812 | 0.03261 | 0.4318 | 0.9091 | 0.4375 | 0.562 | 1.108 | 6.023 | 5.138 | 7.804 | 0.01336 | 0.01632 | 0.0227 | 0.01081 | 0.009219 | 0.01794 | 1.035 | 4.852 | 1.442 | 2.508 | 1.808 | 4.863 | 0.8969 | 3.753 | 1.07 |
| stoichiometry + signal | Raman | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | Raman | 352 | 348 | 1.362 | 1.13 | 1.497 | 0.1676 | 0.1473 | 0.1165 | 0.04011 | 0.2784 | 0.5597 | 0.6283 | 0.8174 | 1.852 | 5.918 | 4.533 | 6.655 | 0.0165 | 0.0165 | 0.03445 | 0.008781 | 0.007091 | 0.01182 | 1.349 | 7.13 | 1.698 | 2.977 | 2.322 | 11.36 | 0.8879 | 4.429 | 1.062 |
| stoichiometry + signal | INS | 352 | 352 | 1.006 | 0.8197 | 1.109 | 0.3068 | 0.07567 | 0.2472 | 0.01496 | 0.2443 | 0.9375 | 0.5692 | 0.6821 | 1.293 | 14.21 | 13.06 | 15.81 | 0.01913 | 0.02339 | 0.03934 | 0.03071 | 0.02626 | 0.04138 | 1.298 | 4.057 | 1.101 | 2.07 | 1.276 | 2.706 | 0.8243 | 3.578 | 1.115 |
| stoichiometry + signal + space group | INS | 352 | 352 | 0.977 | 0.7832 | 1.056 | 0.554 | 0.06918 | 0.4801 | 0.02934 | 0.5 | 0.9091 | 0.3917 | 0.5018 | 0.9777 | 7.275 | 6.669 | 4.89 | 0.01121 | 0.01467 | 0.02551 | 0.01703 | 0.01509 | 0.009658 | 1.421 | 3.921 | 1.041 | 1.936 | 1.246 | 3.249 | 0.9067 | 3.478 | 1.102 |
| stoichiometry + signal | UV-Vis | 352 | 350 | 1.119 | 0.9361 | 1.246 | 0.1932 | 0.115 | 0.1449 | 0.01982 | 0.1761 | 0.8949 | 0.7118 | 0.9352 | 2.13 | 15.33 | 14.08 | 18.29 | 0.02464 | 0.0297 | 0.07457 | 0.03374 | 0.03102 | 0.04676 | 1.092 | 4.936 | 1.183 | 2.135 | 1.509 | 4.387 | 0.7624 | 3.601 | 1.11 |
| stoichiometry + signal + space group | UV-Vis | 352 | 349 | 0.9971 | 0.7779 | 1.097 | 0.3977 | 0.1028 | 0.3182 | 0.02995 | 0.483 | 0.8949 | 0.5283 | 0.621 | 1.189 | 6.362 | 5.999 | 6.796 | 0.01489 | 0.01423 | 0.03213 | 0.01202 | 0.0121 | 0.01445 | 1.002 | 4.309 | 1.407 | 2.51 | 1.832 | 6.751 | 0.925 | 3.577 | 1.014 |
| stoichiometry + signal | eDOS | 352 | 347 | 1.346 | 1.007 | 1.43 | 0.267 | 0.07034 | 0.233 | 0.02332 | 0.2415 | 0.8835 | 0.7287 | 0.8335 | 1.528 | 13.83 | 12.46 | 14.23 | 0.02933 | 0.03123 | 0.04916 | 0.03056 | 0.02761 | 0.03495 | 1.644 | 6.052 | 1.357 | 2.5 | 1.629 | 4.189 | 0.8932 | 4.126 | 1.168 |
| stoichiometry + signal + space group | eDOS | 352 | 348 | 1.394 | 0.9435 | 1.456 | 0.4631 | 0.07867 | 0.375 | 0.02458 | 0.5312 | 0.8438 | 0.5954 | 0.6413 | 1.123 | 7.186 | 6.157 | 6.503 | 0.02658 | 0.02056 | 0.0362 | 0.01496 | 0.0133 | 0.01377 | 2.116 | 6.344 | 1.302 | 2.387 | 1.598 | 4.771 | 0.9593 | 3.792 | 1.155 |
| stoichiometry + signal | NQR | 352 | 350 | 1.574 | 1.037 | 1.642 | 0.2955 | 0.09574 | 0.2244 | 0.0297 | 0.2386 | 0.9545 | 0.6359 | 0.8303 | 1.514 | 11.47 | 8.67 | 12.28 | 0.03221 | 0.04143 | 0.0521 | 0.02039 | 0.01515 | 0.02752 | 1.342 | 7.462 | 0.9849 | 1.845 | 1.152 | 2.275 | 0.8693 | 4.038 | 1.167 |
| stoichiometry + signal + space group | NQR | 352 | 349 | 1.666 | 1.113 | 1.755 | 0.4489 | 0.1399 | 0.2869 | 0.03986 | 0.4375 | 0.9545 | 0.5429 | 0.5944 | 1.309 | 6.236 | 5.094 | 5.967 | 0.02663 | 0.02124 | 0.04778 | 0.01019 | 0.008895 | 0.01173 | 1.438 | 8.668 | 1.143 | 2.121 | 1.35 | 2.76 | 0.9262 | 4.113 | 1.174 |

### EXP2 metrics: Mistral-Nemo-Instruct-2407-bnb-4bit, text model, signal as text

| information configuration | modality | counts.n_test | counts.by_status.scored | ccRMSD.value | ccRMSD.mean | PDD.root_mean_square | RMSE.AtomGen.match_rate_test_set | RMSE.AtomGen.mean_cartesian_rms_angstrom | RMSE.strict.match_rate_test_set | RMSE.strict.mean_cartesian_rms_angstrom | space_group.match_rate_test_set | composition.match_rate_test_set | MAE.average_mae.a | MAE.average_mae.b | MAE.average_mae.c | MAE.average_mae.alpha | MAE.average_mae.beta | MAE.average_mae.gamma | KLD.a | KLD.b | KLD.c | KLD.alpha | KLD.beta | KLD.gamma | density.mean | volume_per_atom.mean | aligned.aligned_rmse.mean | aligned.chamfer.mean | aligned.hausdorff.mean | aligned.sinkhorn.mean | aligned.matched_fraction.mean | XRD.wasserstein.mean | XRD.rwp.mean |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| stoichiometry | XRD | 352 | 349 | 1.259 | 1.051 | 1.367 | 0.2585 | 0.1031 | 0.1903 | 0.02039 | 0.2358 | 0.9744 | 0.8164 | 0.9241 | 2.138 | 15.23 | 12.51 | 16.84 | 0.03459 | 0.0346 | 0.1003 | 0.03339 | 0.02845 | 0.04223 | 1.804 | 5.562 | 1.318 | 2.441 | 1.548 | 3.208 | 0.8392 | 4.31 | 1.197 |
| stoichiometry + space group | XRD | 352 | 351 | 1.367 | 0.9957 | 1.438 | 0.4602 | 0.1256 | 0.321 | 0.03338 | 0.4773 | 0.9205 | 0.5848 | 0.6536 | 1.362 | 7.368 | 6.683 | 6.365 | 0.0238 | 0.02018 | 0.0427 | 0.01525 | 0.0143 | 0.01341 | 1.923 | 6.383 | 1.262 | 2.323 | 1.519 | 3.832 | 0.9234 | 4.095 | 1.149 |
| stoichiometry + signal | XRD | 352 | 351 | 1.277 | 1.043 | 1.372 | 0.2926 | 0.1348 | 0.2017 | 0.01935 | 0.2415 | 0.9119 | 0.6287 | 0.7414 | 1.408 | 10.92 | 9.473 | 11.17 | 0.02419 | 0.02635 | 0.05704 | 0.02349 | 0.01958 | 0.02484 | 1.557 | 5.92 | 1.144 | 2.117 | 1.349 | 2.917 | 0.8358 | 3.901 | 1.153 |
| stoichiometry + signal + space group | XRD | 352 | 350 | 1.251 | 1.038 | 1.332 | 0.429 | 0.1023 | 0.3295 | 0.0349 | 0.4119 | 0.9602 | 0.601 | 0.887 | 1.405 | 8.865 | 6.939 | 6.44 | 0.02127 | 0.02812 | 0.04095 | 0.0215 | 0.01517 | 0.01352 | 2.392 | 5.555 | 1.085 | 1.999 | 1.287 | 2.864 | 0.8461 | 4.213 | 1.175 |
| stoichiometry | STEM | 352 | 352 | 1.59 | 1.072 | 1.632 | 0.696 | 0.09865 | 0.6364 | 0.08992 | 0.5057 | 0.9744 | 0.2457 | 0.2921 | 0.5493 | 0 | 0 | 7.227 | 0.00604 | 0.008009 | 0.00141 | 0 | 0 | 0.007672 | 0.2801 | 10.94 | 0.5023 | 0.9659 | 0.5776 | 1.31 | 0.9776 | 3.323 | 0.3051 |
| stoichiometry + space group | STEM | 352 | 351 | 24.82 | 1.907 | 24.82 | 0.9716 | 0.05426 | 0.9176 | 0.04723 | 0.875 | 0.9943 | 0.7763 | 1.111 | 1.344 | 0 | 0 | 0.5891 | 0.1322 | 0.1891 | 0.04601 | 0 | 0 | 0.0003088 | 0.1874 | 1.277e+04 | 0.6889 | 1.349 | 0.7387 | 1.645 | 0.9972 | 2.206 | 0.1881 |
| stoichiometry + signal | STEM | 352 | 351 | 1.186 | 0.6863 | 1.227 | 0.8807 | 0.09484 | 0.821 | 0.08837 | 0.6108 | 0.9574 | 0.1099 | 0.148 | 0.3723 | 0 | 0 | 1.441 | 0.002904 | 0.003514 | 0.0008584 | 0 | 0 | 0.001274 | 0.144 | 6.395 | 0.4127 | 0.787 | 0.4858 | 1.147 | 0.9806 | 2.709 | 0.2165 |
| stoichiometry + signal + space group | STEM | 352 | 352 | 0.9659 | 0.4438 | 1.011 | 0.9517 | 0.05257 | 0.9148 | 0.04559 | 0.8381 | 0.9801 | 0.1042 | 0.1234 | 0.2557 | 0 | 0 | 0.649 | 0.00282 | 0.003047 | 0.0004088 | 0 | 0 | 0.0003668 | 0.0965 | 4.962 | 0.3451 | 0.6547 | 0.4086 | 1.034 | 0.9891 | 1.723 | 0.1653 |
| stoichiometry | IR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | IR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | IR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | IR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry | Raman | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | Raman | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | Raman | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | Raman | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry | INS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | INS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | INS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | INS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry | UV-Vis | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | UV-Vis | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | UV-Vis | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | UV-Vis | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry | eDOS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | eDOS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | eDOS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | eDOS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry | NQR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | NQR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | NQR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | NQR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |

### EXP2 metrics: Pixtral-12B-2409-bnb-4bit, vision model, signal as text

| information configuration | modality | counts.n_test | counts.by_status.scored | ccRMSD.value | ccRMSD.mean | PDD.root_mean_square | RMSE.AtomGen.match_rate_test_set | RMSE.AtomGen.mean_cartesian_rms_angstrom | RMSE.strict.match_rate_test_set | RMSE.strict.mean_cartesian_rms_angstrom | space_group.match_rate_test_set | composition.match_rate_test_set | MAE.average_mae.a | MAE.average_mae.b | MAE.average_mae.c | MAE.average_mae.alpha | MAE.average_mae.beta | MAE.average_mae.gamma | KLD.a | KLD.b | KLD.c | KLD.alpha | KLD.beta | KLD.gamma | density.mean | volume_per_atom.mean | aligned.aligned_rmse.mean | aligned.chamfer.mean | aligned.hausdorff.mean | aligned.sinkhorn.mean | aligned.matched_fraction.mean | XRD.wasserstein.mean | XRD.rwp.mean |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| stoichiometry | XRD | 352 | 352 | 1.162 | 0.9665 | 1.256 | 0.2216 | 0.1022 | 0.1619 | 0.01692 | 0.2074 | 0.9318 | 0.7772 | 1.102 | 1.856 | 14.17 | 11.59 | 14.64 | 0.03268 | 0.0424 | 0.08102 | 0.0324 | 0.026 | 0.03427 | 1.664 | 4.478 | 1.152 | 2.12 | 1.37 | 2.936 | 0.834 | 4.071 | 1.161 |
| stoichiometry + space group | XRD | 352 | 350 | 1.517 | 1.141 | 1.594 | 0.4148 | 0.1271 | 0.2926 | 0.02678 | 0.4347 | 0.9602 | 0.6873 | 0.7699 | 1.435 | 5.764 | 4.536 | 5.782 | 0.02713 | 0.02482 | 0.05147 | 0.01118 | 0.009453 | 0.01162 | 1.999 | 7.873 | 1.182 | 2.163 | 1.425 | 3.319 | 0.8782 | 4.424 | 1.194 |
| stoichiometry + signal | XRD | 352 | 351 | 1.368 | 1.183 | 1.444 | 0.2273 | 0.1484 | 0.1449 | 0.01901 | 0.1903 | 0.9574 | 0.7506 | 1.173 | 1.81 | 12.69 | 10.8 | 10.8 | 0.02548 | 0.03785 | 0.06867 | 0.02565 | 0.02122 | 0.02093 | 3.092 | 6.053 | 1.186 | 2.2 | 1.396 | 3.028 | 0.8335 | 4.778 | 1.208 |
| stoichiometry + signal + space group | XRD | 352 | 350 | 1.295 | 0.9007 | 1.365 | 0.4716 | 0.1191 | 0.3523 | 0.03387 | 0.4631 | 0.9517 | 0.5177 | 0.5172 | 1.147 | 5.742 | 4.652 | 5.133 | 0.0236 | 0.0166 | 0.04286 | 0.01141 | 0.009199 | 0.01058 | 1.639 | 5.697 | 1.298 | 2.367 | 1.58 | 4.039 | 0.9338 | 3.846 | 1.056 |
| stoichiometry | STEM | 352 | 351 | 1.391 | 1.01 | 1.44 | 0.733 | 0.1122 | 0.6591 | 0.1034 | 0.4886 | 0.9886 | 0.2464 | 0.2947 | 0.6109 | 0 | 0 | 7.269 | 0.005143 | 0.00736 | 0.001432 | 0 | 0 | 0.007734 | 0.3006 | 10.26 | 0.5351 | 1.024 | 0.6158 | 1.4 | 0.9907 | 3.677 | 0.3325 |
| stoichiometry + space group | STEM | 352 | 351 | 1.31 | 0.8458 | 1.357 | 0.9148 | 0.07755 | 0.8551 | 0.06663 | 0.7727 | 0.9574 | 0.281 | 0.2823 | 0.4158 | 0 | 0 | 0.9011 | 0.008683 | 0.007337 | 0.0008678 | 0 | 0 | 0.0005674 | 0.2819 | 10.06 | 0.4285 | 0.819 | 0.4959 | 1.222 | 0.9909 | 2.732 | 0.2443 |
| stoichiometry + signal | STEM | 352 | 352 | 0.9855 | 0.5451 | 1.022 | 0.8977 | 0.06928 | 0.8494 | 0.06293 | 0.7301 | 0.9886 | 0.1155 | 0.1624 | 0.3843 | 0 | 0 | 2.129 | 0.003492 | 0.005061 | 0.0008595 | 0 | 0 | 0.002143 | 0.1226 | 5.04 | 0.38 | 0.7238 | 0.4455 | 1.109 | 0.9857 | 2.396 | 0.2169 |
| stoichiometry + signal + space group | STEM | 352 | 352 | 0.8786 | 0.524 | 0.9269 | 0.929 | 0.06152 | 0.8892 | 0.05383 | 0.8295 | 0.9716 | 0.1513 | 0.1784 | 0.3041 | 0 | 0 | 0.7092 | 0.003727 | 0.004421 | 0.0004456 | 0 | 0 | 0.0004588 | 0.1394 | 5.327 | 0.3682 | 0.7078 | 0.424 | 1.06 | 0.9896 | 2.291 | 0.1946 |
| stoichiometry | IR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | IR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | IR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | IR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry | Raman | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | Raman | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | Raman | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | Raman | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry | INS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | INS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | INS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | INS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry | UV-Vis | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | UV-Vis | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | UV-Vis | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | UV-Vis | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry | eDOS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | eDOS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | eDOS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | eDOS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry | NQR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + space group | NQR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | NQR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | NQR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |

### EXP2 metrics: Pixtral-12B-2409-bnb-4bit, vision model, signal as an image

| information configuration | modality | counts.n_test | counts.by_status.scored | ccRMSD.value | ccRMSD.mean | PDD.root_mean_square | RMSE.AtomGen.match_rate_test_set | RMSE.AtomGen.mean_cartesian_rms_angstrom | RMSE.strict.match_rate_test_set | RMSE.strict.mean_cartesian_rms_angstrom | space_group.match_rate_test_set | composition.match_rate_test_set | MAE.average_mae.a | MAE.average_mae.b | MAE.average_mae.c | MAE.average_mae.alpha | MAE.average_mae.beta | MAE.average_mae.gamma | KLD.a | KLD.b | KLD.c | KLD.alpha | KLD.beta | KLD.gamma | density.mean | volume_per_atom.mean | aligned.aligned_rmse.mean | aligned.chamfer.mean | aligned.hausdorff.mean | aligned.sinkhorn.mean | aligned.matched_fraction.mean | XRD.wasserstein.mean | XRD.rwp.mean |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| stoichiometry + signal | XRD | 352 | 352 | 1.242 | 1.023 | 1.335 | 0.2216 | 0.1345 | 0.1506 | 0.007963 | 0.1932 | 0.9801 | 0.7494 | 0.9178 | 1.818 | 14.93 | 12.84 | 14.58 | 0.0292 | 0.033 | 0.07113 | 0.03007 | 0.02691 | 0.03365 | 1.805 | 5.201 | 1.244 | 2.284 | 1.463 | 3.093 | 0.8407 | 4.09 | 1.166 |
| stoichiometry + signal + space group | XRD | 352 | 351 | 1.179 | 0.9774 | 1.268 | 0.4176 | 0.1096 | 0.3153 | 0.02514 | 0.4062 | 0.9517 | 0.6015 | 0.641 | 1.462 | 7.225 | 5.692 | 6.682 | 0.02481 | 0.01998 | 0.05628 | 0.01527 | 0.01139 | 0.01421 | 2.048 | 4.938 | 1.243 | 2.26 | 1.501 | 3.62 | 0.9106 | 4.122 | 1.14 |
| stoichiometry + signal | STEM | 352 | 352 | 1.329 | 0.9086 | 1.364 | 0.7784 | 0.08814 | 0.733 | 0.08444 | 0.554 | 0.9915 | 0.2113 | 0.2496 | 0.4763 | 0 | 0 | 6.058 | 0.004397 | 0.006229 | 0.001113 | 0 | 0 | 0.006877 | 0.2522 | 8.893 | 0.4681 | 0.8976 | 0.5376 | 1.254 | 0.9912 | 3.238 | 0.2707 |
| stoichiometry + signal + space group | STEM | 352 | 352 | 1.146 | 0.7374 | 1.185 | 0.9261 | 0.06649 | 0.8835 | 0.05925 | 0.804 | 0.983 | 0.2333 | 0.2221 | 0.3924 | 0 | 0 | 0.887 | 0.004937 | 0.003583 | 0.0008425 | 0 | 0 | 0.0006317 | 0.2158 | 8.291 | 0.4053 | 0.7737 | 0.4761 | 1.203 | 0.9905 | 3.38 | 0.2394 |
| stoichiometry + signal | IR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | IR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | Raman | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | Raman | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | INS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | INS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | UV-Vis | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | UV-Vis | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | eDOS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | eDOS | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal | NQR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
| stoichiometry + signal + space group | NQR | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |
