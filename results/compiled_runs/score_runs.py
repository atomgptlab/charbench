"""Score every run listed in manifest.json with one scorer, and write the JSON artifacts.

Reads  manifest.json (written by find_runs.py).
Writes compiled_runs.json          one record per run: the manifest fields plus "scored"
       per_sample_amd_errors.json  for each run, the AMD error of every test material

Every run is scored the same way, whichever source it came from:
  amd_error    for one material: the largest absolute difference between the AMD
               vectors (k = 100) of the predicted and the true crystal, in Angstrom
  ccrmsd       root mean square of amd_error over the scored predictions
  rmsd_matched mean StructureMatcher RMSD over the predictions that match the truth
  match_rate   matched predictions / test-set size
  formula_consistency   predictions with the true reduced formula / test-set size

Needs pymatgen and average-minimum-distance. The env that has both (csp-score)
is aarch64, so run this on a GPU-partition node:  sbatch score_runs.sbatch
"""
import csv
import io
import json
import os
import signal
import warnings
import zipfile
from datetime import date
from multiprocessing import Pool

import amd
import numpy as np
from pymatgen.analysis.structure_matcher import StructureMatcher
from pymatgen.core import Lattice, Structure

warnings.filterwarnings("ignore")
csv.field_size_limit(10**9)

HERE = os.path.dirname(os.path.abspath(__file__))
AMD_K = 100
MATCHER = StructureMatcher(stol=0.5, angle_tol=10, ltol=0.3)
MIN_CELL_VOLUME = 1.0     # cubic Angstrom; a predicted cell smaller than this is not scored
SECONDS_PER_PAIR = 60     # give up on one prediction after this long


def structure_from_poscar(text):
    """A POSCAR written on one line with literal \\n (the AtomGen CSV format)."""
    return Structure.from_str(text.replace("\\n", "\n"), fmt="poscar")


def structure_from_crystal_string(text):
    """Kamal's format: 'a b c' / 'alpha beta gamma' / one 'Element x y z' line per atom."""
    lines = [line for line in text.replace("\\n", "\n").split("\n") if line.strip()]
    a, b, c = [float(x) for x in lines[0].split()][:3]
    alpha, beta, gamma = [float(x) for x in lines[1].split()][:3]
    elements, positions = [], []
    for line in lines[2:]:
        parts = line.split()
        if len(parts) < 4:
            continue
        elements.append(parts[0])
        positions.append([float(parts[1]), float(parts[2]), float(parts[3])])
    return Structure(Lattice.from_parameters(a, b, c, alpha, beta, gamma), elements, positions)


PARSERS = {"poscar_csv": structure_from_poscar, "crystal_json": structure_from_crystal_string}


def read_pairs(run):
    """All (material id, true crystal text, predicted crystal text) of one run."""
    path = run["predictions_file"]
    if run["predictions_format"] == "poscar_csv":
        if path.endswith(".zip"):
            archive = zipfile.ZipFile(path)
            text = archive.read(archive.namelist()[0]).decode()
        else:
            text = open(path).read()
        return [(row["id"], row["target"], row["prediction"]) for row in csv.DictReader(io.StringIO(text))]

    # crystal_json: a list of {"id", "gen" or "generated", maybe "target"}
    targets = {}
    if run["targets_file"]:
        targets = {item["id"]: item["output"] for item in json.load(open(run["targets_file"]))}
    pairs = []
    for item in json.load(open(path)):
        generated = item["gen"] if "gen" in item else item["generated"]
        if isinstance(generated, list):          # the image runs store a one-item list
            generated = generated[0]
        target = item["target"] if "target" in item else targets[item["id"]]
        pairs.append((item["id"], target, generated))
    return pairs


def amd_vector(structure):
    periodic_set = amd.periodicset_from_pymatgen_structure(structure)
    return np.asarray(amd.AMD(periodic_set, AMD_K), dtype=float)


class TookTooLong(Exception):
    pass


def stop_scoring(signal_number, frame):
    raise TookTooLong()


def score_pair(job):
    """Score one prediction. Returns (id, amd_error, rmsd, formula_ok); None where it failed."""
    predictions_format, sample_id, target_text, prediction_text = job
    parse = PARSERS[predictions_format]
    try:
        target = parse(target_text)
        prediction = parse(prediction_text)
    except Exception:
        return sample_id, None, None, False

    # A predicted cell with (almost) no volume is not a crystal, e.g. angles 148/148/64,
    # which add up to 360 degrees. The AMD code never returns on such a cell.
    if prediction.volume < MIN_CELL_VOLUME:
        return sample_id, None, None, False

    formula_ok = prediction.composition.reduced_formula == target.composition.reduced_formula
    amd_error, rmsd = None, None
    signal.signal(signal.SIGALRM, stop_scoring)
    signal.alarm(SECONDS_PER_PAIR)      # safety net for any other prediction that hangs the scorer
    try:
        try:
            difference = float(np.max(np.abs(amd_vector(prediction) - amd_vector(target))))
            if np.isfinite(difference):
                amd_error = difference
        except TookTooLong:
            raise
        except Exception:
            pass
        try:
            match = MATCHER.get_rms_dist(prediction, target)
            if match:
                rmsd = float(match[0])
        except TookTooLong:
            raise
        except Exception:
            pass
    except TookTooLong:
        print(f"gave up after {SECONDS_PER_PAIR} s on {sample_id}", flush=True)
    finally:
        signal.alarm(0)
    return sample_id, amd_error, rmsd, formula_ok


def summarize(run, results):
    n_predictions = len(results)
    n_test = run["n_test"] or n_predictions      # Kamal's files hold one row per test material
    amd_errors = np.array([amd_error for _, amd_error, _, _ in results if amd_error is not None])
    rmsds = [rmsd for _, _, rmsd, _ in results if rmsd is not None]
    n_formula_ok = sum(formula_ok for _, _, _, formula_ok in results)
    have_errors = len(amd_errors) > 0
    return {
        "n_test": n_test,
        "n_predictions": n_predictions,
        "n_scored": len(amd_errors),
        "ccrmsd": round(float(np.sqrt(np.mean(amd_errors**2))), 6) if have_errors else None,
        "mean_amd_error": round(float(np.mean(amd_errors)), 6) if have_errors else None,
        "median_amd_error": round(float(np.median(amd_errors)), 6) if have_errors else None,
        "rmsd_matched": round(float(np.mean(rmsds)), 6) if rmsds else None,
        "match_rate": round(len(rmsds) / n_test, 6),
        "formula_consistency": round(n_formula_ok / n_test, 6),
    }


def main():
    manifest = json.load(open(f"{HERE}/manifest.json"))
    n_workers = int(os.environ.get("SLURM_CPUS_PER_TASK", 4))
    per_sample = {}
    with Pool(n_workers) as pool:
        for run in manifest["runs"]:
            jobs = [(run["predictions_format"], *pair) for pair in read_pairs(run)]
            results = pool.map(score_pair, jobs, chunksize=20)
            run["scored"] = summarize(run, results)
            per_sample[run["run_id"]] = {sample_id: amd_error for sample_id, amd_error, _, _ in results}
            print(run["run_id"], run["scored"], flush=True)

    meta = {
        "generated": str(date.today()),
        "made_by": "results/compiled_runs/find_runs.py then score_runs.py",
        "sources": manifest["sources"],
        "metrics": {
            "amd_error": f"max |AMD(prediction) - AMD(target)|, k = {AMD_K}, Angstrom",
            "ccrmsd": "sqrt(mean(amd_error^2)) over n_scored predictions",
            "mean_amd_error / median_amd_error": "over n_scored predictions",
            "rmsd_matched": "mean StructureMatcher RMSD (stol 0.5, angle_tol 10, ltol 0.3) over matched predictions",
            "match_rate": "matched predictions / n_test",
            "formula_consistency": "predictions with the target's reduced formula / n_test",
            "n_test / n_predictions / n_scored": "test-set size / rows in the predictions file / rows with an AMD error",
            "not scored": f"predictions that cannot be read as a crystal, or whose cell volume is below {MIN_CELL_VOLUME} cubic Angstrom, "
                          f"or that take the scorer longer than {SECONDS_PER_PAIR} s; they are left out of ccrmsd and count as failures in match_rate and formula_consistency",
        },
    }
    compiled = {"_meta": meta, "runs": manifest["runs"],
                "runs_without_predictions": manifest["runs_without_predictions"]}
    json.dump(compiled, open(f"{HERE}/compiled_runs.json", "w"), indent=1)
    json.dump({"_meta": meta, "amd_error": per_sample}, open(f"{HERE}/per_sample_amd_errors.json", "w"))
    print(f"wrote compiled_runs.json and per_sample_amd_errors.json in {HERE}")


if __name__ == "__main__":
    main()
