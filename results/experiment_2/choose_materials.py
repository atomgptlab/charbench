#!/usr/bin/env python3
"""Choose the 10 test materials of every modality for Experiment 2.

The 10 ids are drawn at random (seed 676767) from all test ids of the
modality. The same 10 are used for both models and all four information
configurations; the script checks that the four configurations of a modality
really have the same test ids. Writes materials.json next to this script.

    python choose_materials.py        (on the login node: conda activate atomgpt)
"""
import json
import random

from datasets import load_from_disk

from runs import CONFIGURATIONS, HERE, MATERIALS_PER_MODALITY, MODALITIES, REPO, SEED

materials = {}
for modality in MODALITIES:
    test_ids = None
    for configuration in CONFIGURATIONS:
        path = REPO / "datasets" / "experiment_1" / modality / configuration
        ids = sorted(load_from_disk(str(path))["test"]["id"])
        if test_ids is None:
            test_ids = ids
        if ids != test_ids:
            raise SystemExit(f"{modality}: {configuration} has different test ids")
    materials[modality] = random.Random(SEED).sample(test_ids, MATERIALS_PER_MODALITY)
    print(modality, f"({len(test_ids)} test ids):", " ".join(materials[modality]))

out = HERE / "materials.json"
out.write_text(json.dumps(materials, indent=4) + "\n")
print("Wrote", out)
