"""The SQLite database of scored results: its tables, and the function that ports one run.

The database file is results/database/results.sqlite. It is rebuilt from the
atombench_scores.json files of the run directories, so it is not committed to git.

A run directory can hold two score files, and the database has two tables for each:

    atombench_scores.json    written by paper/numerics/compile_results.py: the metrics
                             the manuscript's tables use (ccRMSD, StructureMatcher,
                             lattice-parameter errors) and the AMD error per material
    atombench_metrics.json   written by score_with_atombench.py: the full metric suite
                             of AtomBench and one record per test structure

Tables

    runs               one row per run directory: which experiment, model, modality,
                       configuration and so on. A label that an experiment does not have
                       is NULL (for example "pair" outside Experiment 3).
    scores             from atombench_scores.json. One row per run and score name: every
                       entry of the "scored" block (ccrmsd, n_scored, mae_a, ...).
    material_errors    from atombench_scores.json. One row per run and test material:
                       the AMD error of the prediction.
    atombench_metrics  from atombench_metrics.json. One row per run and metric. The name
                       is the path of the number in AtomBench's metrics dictionary,
                       joined by dots: ccRMSD.value, RMSE.AtomGen.match_rate,
                       RMSE.strict.mean_crmse, PDD.mean, XRD.rwp.median,
                       crystal_system_mae.cubic.mae.a, counts.by_status.scored, ...
    atombench_records  from atombench_metrics.json. One row per run and row of the
                       predictions csv, with every per-structure value of AtomBench
                       (see the docstring of atombench/metrics.py for each column).

A run that has no atombench_scores.json yet has scores_written NULL in runs and no rows
in scores and material_errors. A run that has no atombench_metrics.json yet has
atombench_metrics_written NULL and no rows in atombench_metrics and atombench_records.

Only the standard library is used, so this runs on any node:

    import database
    connection = database.open_database()
"""
import json
import sqlite3
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATABASE_FILE = HERE / "results.sqlite"

# The columns of the runs table that describe a run. port_run takes them as "labels".
LABEL_COLUMNS = [
    "model",                  # Hugging Face repository id of the model
    "model_class",            # Experiment 1: qwen3 or gemma-3
    "parameters_billion",     # Experiment 1
    "modality",
    "configuration",          # formula, formula_spg, formula_signal, formula_signal_spg
    "space_group_in_prompt",  # 1 or 0
    "signal_in_prompt",       # 1 or 0
    "pair",                   # Experiment 3: qwen, llama, mistral
    "arm",                    # Experiment 3: llm_text, vlm_text, vlm_image
    "representation",         # Experiment 3: text or image
    "lookup_rule",            # retrieval baseline: formula_only, oracle, random, ...
]

# The columns of the atombench_records table after run_id and row_number. They are the
# keys of one per-structure record of atombench.metrics.score_table, with "id" stored
# as material_id. True and False are stored as 1 and 0.
RECORD_COLUMNS = [
    "material_id", "status", "detail",
    "target_a", "target_b", "target_c", "target_alpha", "target_beta", "target_gamma",
    "prediction_a", "prediction_b", "prediction_c", "prediction_alpha", "prediction_beta", "prediction_gamma",
    "crystal_system",
    "matched", "matcher_rms", "matched_strict", "matcher_rms_strict",
    "target_volume", "amd_distance", "pdd_distance",
    "target_density", "prediction_density",
    "target_volume_per_atom", "prediction_volume_per_atom",
    "target_space_group", "prediction_space_group", "space_group_match",
    "aligned_rmse", "chamfer", "hausdorff", "sinkhorn", "matched_fraction",
    "xrd_wasserstein", "xrd_rwp",
    "composition_match",
]

TABLES = """
CREATE TABLE IF NOT EXISTS runs (
    run_id                INTEGER PRIMARY KEY,
    experiment            TEXT NOT NULL,
    run_directory         TEXT NOT NULL UNIQUE,   -- relative to the repository
    model                 TEXT,
    model_class           TEXT,
    parameters_billion    REAL,
    modality              TEXT,
    configuration         TEXT,
    space_group_in_prompt INTEGER,
    signal_in_prompt      INTEGER,
    pair                  TEXT,
    arm                   TEXT,
    representation        TEXT,
    lookup_rule           TEXT,
    scores_written        TEXT,                   -- when atombench_scores.json was written
    atombench_metrics_written TEXT,               -- when atombench_metrics.json was written
    atombench_commit      TEXT,                   -- git commit of AtomBench that wrote it
    ported                TEXT NOT NULL           -- when this row was last ported
);
CREATE TABLE IF NOT EXISTS scores (
    run_id INTEGER NOT NULL REFERENCES runs(run_id),
    name   TEXT NOT NULL,
    value  REAL,
    PRIMARY KEY (run_id, name)
);
CREATE TABLE IF NOT EXISTS material_errors (
    run_id      INTEGER NOT NULL REFERENCES runs(run_id),
    material_id TEXT NOT NULL,
    amd_error   REAL,                             -- Angstrom; NULL if it could not be computed
    PRIMARY KEY (run_id, material_id)
);
CREATE TABLE IF NOT EXISTS atombench_metrics (
    run_id INTEGER NOT NULL REFERENCES runs(run_id),
    name   TEXT NOT NULL,
    value  REAL,
    PRIMARY KEY (run_id, name)
);
CREATE TABLE IF NOT EXISTS atombench_records (
    run_id      INTEGER NOT NULL REFERENCES runs(run_id),
    row_number  INTEGER NOT NULL,                 -- row of the predictions csv, from 0
    """ + ",\n    ".join(RECORD_COLUMNS) + """,
    PRIMARY KEY (run_id, row_number)
);
"""


def flatten(metrics, prefix=""):
    """The numbers of AtomBench's nested metrics dictionary as {dotted name: number}.

    {"ccRMSD": {"value": 1.2}} becomes {"ccRMSD.value": 1.2}. The list of crystal
    systems becomes crystal_system_mae.<crystal system>.<...>. Text is left out.
    """
    flat = {}
    for key, value in metrics.items():
        name = f"{prefix}{key}"
        if isinstance(value, dict):
            flat.update(flatten(value, name + "."))
        elif isinstance(value, list):       # crystal_system_mae.by_system
            for entry in value:
                rest = {k: v for k, v in entry.items() if k != "crystal_system"}
                flat.update(flatten(rest, f"{prefix}{entry['crystal_system']}."))
        elif isinstance(value, (int, float)) or value is None:
            flat[name] = value
    return flat


def open_database(database_file=DATABASE_FILE):
    """Open the database, creating the file and the tables if they do not exist."""
    connection = sqlite3.connect(database_file)
    connection.executescript(TABLES)
    return connection


def port_run(connection, experiment, run_directory, labels):
    """Copy one run into the database, replacing what the database held for it.

    labels is a dict with any of LABEL_COLUMNS. Returns two values: whether the run has
    atombench_scores.json, and whether it has atombench_metrics.json.
    """
    run_directory = Path(run_directory)
    unknown = set(labels) - set(LABEL_COLUMNS)
    if unknown:
        raise ValueError(f"unknown labels: {sorted(unknown)}")

    scored, amd_errors, scores_written = {}, {}, None
    score_file = run_directory / "atombench_scores.json"
    if score_file.exists():
        saved = json.loads(score_file.read_text())
        scored = saved["scored"]
        amd_errors = saved.get("amd_errors", {})
        scores_written = datetime.fromtimestamp(score_file.stat().st_mtime).isoformat(timespec="seconds")

    metrics, records, metrics_written, atombench_commit = {}, [], None, None
    metrics_file = run_directory / "atombench_metrics.json"
    if metrics_file.exists():
        saved = json.loads(metrics_file.read_text())
        metrics = flatten(saved["metrics"])
        records = saved["records"]
        atombench_commit = saved["atombench_commit"]
        metrics_written = datetime.fromtimestamp(metrics_file.stat().st_mtime).isoformat(timespec="seconds")

    row = {column: labels.get(column) for column in LABEL_COLUMNS}
    row["experiment"] = experiment
    row["run_directory"] = str(run_directory.resolve().relative_to(REPO))
    row["scores_written"] = scores_written
    row["atombench_metrics_written"] = metrics_written
    row["atombench_commit"] = atombench_commit
    row["ported"] = datetime.now().isoformat(timespec="seconds")

    columns = list(row)
    with connection:  # one transaction: all of the run is replaced, or nothing is
        connection.execute(
            f"INSERT INTO runs ({', '.join(columns)}) VALUES ({', '.join('?' for _ in columns)}) "
            "ON CONFLICT(run_directory) DO UPDATE SET "
            + ", ".join(f"{column} = excluded.{column}" for column in columns),
            [row[column] for column in columns],
        )
        run_id = connection.execute(
            "SELECT run_id FROM runs WHERE run_directory = ?", [row["run_directory"]]).fetchone()[0]
        connection.execute("DELETE FROM scores WHERE run_id = ?", [run_id])
        connection.execute("DELETE FROM material_errors WHERE run_id = ?", [run_id])
        connection.executemany(
            "INSERT INTO scores VALUES (?, ?, ?)",
            [(run_id, name, value) for name, value in scored.items()])
        connection.executemany(
            "INSERT INTO material_errors VALUES (?, ?, ?)",
            [(run_id, material_id, error) for material_id, error in amd_errors.items()])
        connection.execute("DELETE FROM atombench_metrics WHERE run_id = ?", [run_id])
        connection.execute("DELETE FROM atombench_records WHERE run_id = ?", [run_id])
        connection.executemany(
            "INSERT INTO atombench_metrics VALUES (?, ?, ?)",
            [(run_id, name, value) for name, value in metrics.items()])
        connection.executemany(
            f"INSERT INTO atombench_records VALUES (?, ?, {', '.join('?' for _ in RECORD_COLUMNS)})",
            [[run_id, row_number, str(record["id"])] + [record[column] for column in RECORD_COLUMNS[1:]]
             for row_number, record in enumerate(records)])
    return bool(scored), bool(metrics)
