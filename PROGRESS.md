# Progress of the experiment runs

Written by `results/progress/make_progress_page.py` on 2026-12-11 at 09:13.

✓ means the run is complete and - means the run is not complete. A run of EXP1 or EXP2 is complete when its predictions file and its misses file together hold one row per test record. A run of EXP3 is complete when its `samples/summary.json` exists.

| experiment | directory | complete runs |
|---|---|---|
| EXP1, model size ladders | `results/experiment_1` | 227 of 288 |
| EXP2, vision versus text | `results/experiment_3` | 155 of 240 |
| EXP3, error histograms from sampled structures | `results/experiment_2` | 56 of 56 |

## EXP1: model size ladders

| model | complete runs |
|---|---|
| Qwen3-0.6B-unsloth-bnb-4bit | 28 of 32 |
| Qwen3-1.7B-unsloth-bnb-4bit | 28 of 32 |
| Qwen3-4B-unsloth-bnb-4bit | 28 of 32 |
| Qwen3-8B-unsloth-bnb-4bit | 27 of 32 |
| Qwen3-14B-unsloth-bnb-4bit | 20 of 32 |
| gemma-3-270m-it-unsloth-bnb-4bit | 28 of 32 |
| gemma-3-1b-it-unsloth-bnb-4bit | 27 of 32 |
| gemma-3-4b-it-unsloth-bnb-4bit | 28 of 32 |
| gemma-3-12b-it-unsloth-bnb-4bit | 13 of 32 |

### Qwen3-0.6B-unsloth-bnb-4bit (28 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |
| stoichiometry + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |

### Qwen3-1.7B-unsloth-bnb-4bit (28 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |
| stoichiometry + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |

### Qwen3-4B-unsloth-bnb-4bit (28 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |
| stoichiometry + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |

### Qwen3-8B-unsloth-bnb-4bit (27 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |
| stoichiometry + space group | ✓ | ✓ | ✓ | ✓ | ✓ | - | ✓ | - |
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |

### Qwen3-14B-unsloth-bnb-4bit (20 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |
| stoichiometry + space group | - | ✓ | ✓ | ✓ | ✓ | - | ✓ | - |
| stoichiometry + signal | - | ✓ | - | ✓ | - | - | ✓ | - |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | - | ✓ | - | ✓ | - |

### gemma-3-270m-it-unsloth-bnb-4bit (28 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |
| stoichiometry + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |

### gemma-3-1b-it-unsloth-bnb-4bit (27 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |
| stoichiometry + space group | ✓ | ✓ | ✓ | ✓ | ✓ | - | ✓ | - |
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |

### gemma-3-4b-it-unsloth-bnb-4bit (28 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |
| stoichiometry + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |

### gemma-3-12b-it-unsloth-bnb-4bit (13 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | - |
| stoichiometry + space group | - | ✓ | ✓ | ✓ | ✓ | - | - | - |
| stoichiometry + signal | ✓ | ✓ | - | - | - | - | - | - |
| stoichiometry + signal + space group | - | - | - | - | - | - | - | - |

## EXP2: vision versus text

The vision model with the signal as an image has no runs without a signal, because those would repeat the runs of the vision model with the signal as text.

| model | signal | complete runs |
|---|---|---|
| Qwen3-8B-unsloth-bnb-4bit | text model, signal as text | 32 of 32 |
| Qwen3-VL-8B-Instruct-unsloth-bnb-4bit | vision model, signal as text | 26 of 32 |
| Qwen3-VL-8B-Instruct-unsloth-bnb-4bit | vision model, signal as an image | 16 of 16 |
| Meta-Llama-3.1-8B-Instruct-bnb-4bit | text model, signal as text | 32 of 32 |
| Llama-3.2-11B-Vision-Instruct-unsloth-bnb-4bit | vision model, signal as text | 14 of 32 |
| Llama-3.2-11B-Vision-Instruct-unsloth-bnb-4bit | vision model, signal as an image | 15 of 16 |
| Mistral-Nemo-Instruct-2407-bnb-4bit | text model, signal as text | 8 of 32 |
| Pixtral-12B-2409-bnb-4bit | vision model, signal as text | 8 of 32 |
| Pixtral-12B-2409-bnb-4bit | vision model, signal as an image | 4 of 16 |

### Qwen3-8B-unsloth-bnb-4bit: text model, signal as text (32 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### Qwen3-VL-8B-Instruct-unsloth-bnb-4bit: vision model, signal as text (26 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal + space group | - | - | - | - | - | - | ✓ | ✓ |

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

### Llama-3.2-11B-Vision-Instruct-unsloth-bnb-4bit: vision model, signal as text (14 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | - | - | - | - | - | - | ✓ | ✓ |
| stoichiometry + space group | - | - | - | - | - | - | ✓ | ✓ |
| stoichiometry + signal | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal + space group | - | - | - | - | - | - | ✓ | ✓ |

### Llama-3.2-11B-Vision-Instruct-unsloth-bnb-4bit: vision model, signal as an image (15 of 16)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry + signal | ✓ | ✓ | - | ✓ | ✓ | ✓ | ✓ | ✓ |
| stoichiometry + signal + space group | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

### Mistral-Nemo-Instruct-2407-bnb-4bit: text model, signal as text (8 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | - | - | - | - | - | - | ✓ | ✓ |
| stoichiometry + space group | - | - | - | - | - | - | ✓ | ✓ |
| stoichiometry + signal | - | - | - | - | - | - | ✓ | ✓ |
| stoichiometry + signal + space group | - | - | - | - | - | - | ✓ | ✓ |

### Pixtral-12B-2409-bnb-4bit: vision model, signal as text (8 of 32)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry | - | - | - | - | - | - | ✓ | ✓ |
| stoichiometry + space group | - | - | - | - | - | - | ✓ | ✓ |
| stoichiometry + signal | - | - | - | - | - | - | ✓ | ✓ |
| stoichiometry + signal + space group | - | - | - | - | - | - | ✓ | ✓ |

### Pixtral-12B-2409-bnb-4bit: vision model, signal as an image (4 of 16)

| information configuration | NQR | IR | Raman | INS | UV-Vis | eDOS | XRD | STEM |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| stoichiometry + signal | - | - | - | - | - | - | ✓ | ✓ |
| stoichiometry + signal + space group | - | - | - | - | - | - | ✓ | ✓ |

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
