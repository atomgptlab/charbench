"""Build the shared AtomGPT inputs for one CharacterizationBench modality.

Writes, into datasets/<modality>/data/:
  POSCAR-<jid>.vasp        one per material
  id_prop.csv              train rows first, test rows last
  alpaca_prop_train.json   the exact files atomgpt_inverse_train would build
  alpaca_prop_val.json     from id_prop.csv + POSCARs (val is empty: the
  alpaca_prop_test.json    manuscript splits are train/test only)

Source: the inverse split used in the manuscript (<src>/train.json and
<src>/test.json). The spectrum strings are taken verbatim from that split;
structures are fetched from JARVIS dft_3d by JVASP id.

AtomGPT only rebuilds alpaca_prop_*.json when they are missing from its
output_dir, so a run reuses these by linking them there before training:
  ln -s <this data dir>/alpaca_prop_*.json <output_dir>/

Usage: python make_id_prop_alpaca.py ir [--src DIR] [--out DIR]
Env:   conda activate atomgpt   (needs jarvis-tools)
"""
import argparse
import csv
import json
import os
import re

from jarvis.core.atoms import Atoms
from jarvis.db.figshare import data

HERE = os.path.dirname(os.path.abspath(__file__))

# Prompt pieces shared by every modality; must match the run's config.json
# (instruction / chem_info="formula" / output_prompt / separator).
INSTRUCTION = "Below is a description of a material."
OUTPUT_PROMPT = (
    " Generate atomic structure description with lattice lengths,"
    " angles, coordinates and atom types."
)
SEPARATOR = ","

# Per modality: where the manuscript split lives, the regex that pulls the
# spectrum string out of the split's "input" text, and the `prop` phrase
# (must match "prop" in the run's config.json).
MODALITIES = {
    "ir": {
        "src": "/data/kchoudh2/work/spectragpt/data/ir",
        "value": r"main peaks at: (.*)\.\nGenerate",
        "prop": "infrared (IR) spectrum main peaks",
    },
}


def crystal_string(atoms):
    """Same text format AtomGPT trains on (atomgpt get_crystal_string_t)."""
    return (
        " ".join("{0:.2f}".format(x) for x in atoms.lattice.abc) + "\n"
        + " ".join(str(int(x)) for x in atoms.lattice.angles) + "\n"
        + "\n".join(
            str(t) + " " + " ".join("{0:.3f}".format(x) for x in c)
            for t, c in zip(atoms.elements, atoms.frac_coords)
        )
    )


def alpaca_record(row, out, prop, include_id):
    """One alpaca entry from a parsed id_prop.csv row, as atomgpt builds it
    (inverse_models.main + make_alpaca_json + get_input, chem_info=formula)."""
    val = row[1:]
    if len(val) == 1:
        try:
            val = str(float(val[0]))
        except ValueError:
            val = str(val[0])
    else:
        val = SEPARATOR.join(val)
    # Re-read the written POSCAR, as AtomGPT does, so the text is identical.
    atoms = Atoms.from_poscar(os.path.join(out, row[0]))
    rec = {"id": row[0]} if include_id else {}
    rec["instruction"] = INSTRUCTION
    rec["input"] = (
        "The chemical formula is " + atoms.composition.reduced_formula + " . "
        + "The  " + prop + " is " + val + "." + OUTPUT_PROMPT
    )
    rec["output"] = crystal_string(atoms)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("modality", choices=sorted(MODALITIES))
    ap.add_argument("--src", help="dir with the split's train.json/test.json")
    ap.add_argument("--out", help="default: datasets/<modality>/data")
    a = ap.parse_args()
    spec = MODALITIES[a.modality]
    src = a.src or spec["src"]
    out = a.out or os.path.join(HERE, a.modality, "data")
    value = re.compile(spec["value"])
    os.makedirs(out, exist_ok=True)

    jarvis = {e["jid"]: e["atoms"] for e in data("dft_3d")}
    lines, counts, mismatch = [], {}, 0
    for split in ("train", "test"):
        recs = json.load(open(os.path.join(src, split + ".json")))
        for r in recs:
            atoms = Atoms.from_dict(jarvis[r["id"]])
            if crystal_string(atoms) != r["output"]:
                mismatch += 1
            name = "POSCAR-" + r["id"] + ".vasp"
            atoms.write_poscar(os.path.join(out, name))
            lines.append(name + "," + value.search(r["input"]).group(1))
        counts[split] = len(recs)
    with open(os.path.join(out, "id_prop.csv"), "w") as f:
        f.write("\n".join(lines) + "\n")

    # Parse id_prop.csv back the way AtomGPT does, then split by position.
    rows = list(csv.reader(open(os.path.join(out, "id_prop.csv"))))
    n_train = counts["train"]
    splits = {
        "train": (rows[:n_train], False),
        "val": ([], True),
        "test": (rows[n_train:], True),
    }
    for split, (part, include_id) in splits.items():
        recs = [alpaca_record(r, out, spec["prop"], include_id) for r in part]
        with open(os.path.join(out, "alpaca_prop_%s.json" % split), "w") as f:
            f.write(json.dumps(recs))

    print("wrote", out)
    print("num_train", counts["train"], "num_test", counts["test"],
          "(set these in config.json)")
    print("structures whose text differs from the source split:", mismatch)


if __name__ == "__main__":
    main()
