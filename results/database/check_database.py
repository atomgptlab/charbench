"""Check results/database/results.sqlite against the files it was ported from.

    python3 check_database.py

For every run in the database that has scores, this reads the run's
atombench_scores.json again and compares every score and every material's AMD error.
It does the same for atombench_metrics.json (the full AtomBench suite), and lists the
runs whose ccRMSD differs between the two score files. It also compares the ccRMSD
values of atombench_scores.json with paper/numerics/exp1.json and exp2.json, which
can be older than the score files (a run scored after those files were compiled is
reported as "not in the JSON file", which is not an error).
"""
import json

import database

NUMERICS = database.REPO / "paper" / "numerics"


def same(a, b):
    return a == b or (a is not None and b is not None and abs(a - b) < 1e-9)


def check_against_score_files(connection):
    runs = connection.execute(
        "SELECT run_id, run_directory FROM runs WHERE scores_written IS NOT NULL").fetchall()
    wrong = 0
    for run_id, run_directory in runs:
        saved = json.loads((database.REPO / run_directory / "atombench_scores.json").read_text())
        scores = dict(connection.execute("SELECT name, value FROM scores WHERE run_id = ?", [run_id]))
        errors = dict(connection.execute(
            "SELECT material_id, amd_error FROM material_errors WHERE run_id = ?", [run_id]))
        file_errors = saved.get("amd_errors", {})
        ok = (scores.keys() == saved["scored"].keys() and errors.keys() == file_errors.keys()
              and all(same(scores[name], value) for name, value in saved["scored"].items())
              and all(same(errors[material], value) for material, value in file_errors.items()))
        if not ok:
            wrong += 1
            print("  differs from its score file:", run_directory)
    print(f"score files: {len(runs)} runs with scores checked, {wrong} differ")


def check_against_metrics_files(connection):
    """Compare the two tables of the full AtomBench suite with atombench_metrics.json."""
    runs = connection.execute(
        "SELECT run_id, run_directory FROM runs WHERE atombench_metrics_written IS NOT NULL").fetchall()
    wrong = 0
    for run_id, run_directory in runs:
        saved = json.loads((database.REPO / run_directory / "atombench_metrics.json").read_text())
        in_file = database.flatten(saved["metrics"])
        metrics = dict(connection.execute(
            "SELECT name, value FROM atombench_metrics WHERE run_id = ?", [run_id]))
        columns = database.RECORD_COLUMNS[1:]
        records = connection.execute(
            f"SELECT {', '.join(columns)} FROM atombench_records WHERE run_id = ? ORDER BY row_number",
            [run_id]).fetchall()
        ok = (metrics.keys() == in_file.keys() and len(records) == len(saved["records"])
              and all(same(metrics[name], value) for name, value in in_file.items())
              and all(same(value, record[column])
                      for row, record in zip(records, saved["records"])
                      for value, column in zip(row, columns)))
        if not ok:
            wrong += 1
            print("  differs from its metrics file:", run_directory)
    print(f"metrics files: {len(runs)} runs with the full AtomBench suite checked, {wrong} differ")


def compare_the_two_ccrmsd(connection):
    """ccRMSD of atombench_scores.json against ccRMSD of atombench_metrics.json."""
    rows = connection.execute(
        "SELECT run_directory, scores.value, atombench_metrics.value FROM runs "
        "JOIN scores USING (run_id) JOIN atombench_metrics USING (run_id) "
        "WHERE scores.name = 'ccrmsd' AND atombench_metrics.name = 'ccRMSD.value'").fetchall()
    differ = [(directory, old, new) for directory, old, new in rows
              if old is None or new is None or abs(old - new) > 1e-4]
    print(f"ccRMSD in both score files: {len(rows)} runs, {len(differ)} differ by more than 0.0001 Angstrom")
    for directory, old, new in differ:
        print(f"  {directory}: atombench_scores.json {old}, atombench_metrics.json {new}")


def check_against_compiled_json(connection, json_name, experiment, key_columns):
    """Compare ccRMSD with one of the JSON files of paper/numerics."""
    in_database = {}
    for row in connection.execute(
            f"SELECT {', '.join(key_columns)}, value FROM runs JOIN scores USING (run_id) "
            "WHERE experiment = ? AND name = 'ccrmsd'", [experiment]):
        in_database[row[:-1]] = row[-1]

    agree, differ, only_json, seen = 0, 0, 0, set()
    for run in json.loads((NUMERICS / json_name).read_text())["runs"]:
        if run.get("copied_from") or run["scored"] is None:
            continue
        key = tuple(run[column] for column in key_columns)
        seen.add(key)
        if key not in in_database:
            only_json += 1
        elif same(in_database[key], run["scored"]["ccrmsd"]):
            agree += 1
        else:
            differ += 1
            print(f"  ccRMSD differs: {key}: database {in_database[key]}, {json_name} {run['scored']['ccrmsd']}")
    print(f"{json_name}: {agree} runs agree, {differ} differ, {only_json} are scored only in the JSON file, "
          f"{len(set(in_database) - seen)} are scored in the database and not in the JSON file")


def main():
    connection = database.open_database()
    for table in ["runs", "scores", "material_errors", "atombench_metrics", "atombench_records"]:
        print(f"{table}: {connection.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]} rows")
    check_against_score_files(connection)
    check_against_metrics_files(connection)
    compare_the_two_ccrmsd(connection)
    check_against_compiled_json(connection, "exp1.json", "experiment_1", ["model", "configuration", "modality"])
    check_against_compiled_json(connection, "exp2.json", "experiment_3", ["pair", "arm", "modality", "configuration"])
    connection.close()


if __name__ == "__main__":
    main()
