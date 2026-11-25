#!/usr/bin/env python3
"""Create the results directory tree for one model class.

Given a model class (a top-level key of ../reduced_model_registry.json), creates,
next to this script:

    <model_class>/<model_name>/<dataset_name>/

with one <model_name> per model in the class and one <dataset_name> per dataset
in the dataset map (datasets/hugging_face_source/map.json) that exists. Text-only
models get only the textual datasets; vision models get textual and visual ones.
Existing directories are left alone, so it is safe to re-run.

    python make_model_dirs.py qwen3             # create the directories
    python make_model_dirs.py qwen3 --dry-run   # only report what would be created
    python make_model_dirs.py qwen3 --gitkeep   # also drop a .gitkeep in each leaf
    python make_model_dirs.py --list            # show the available model classes
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_REGISTRY = HERE.parent / "reduced_model_registry.json"
DEFAULT_DATASET_MAP = HERE.parents[1] / "datasets" / "hugging_face_source" / "map.json"
# dataset-map representation -> registry design.representation_arms value
REPRESENTATION_ARM = {"textual": "text", "visual": "image"}


def check_dir_names(names: list[str], what: str) -> None:
    bad = [n for n in names if not n or "/" in n or n in (".", "..")]
    if bad:
        sys.exit(f"{what} unusable as directory names: {bad}")
    dupes = sorted({n for n in names if names.count(n) > 1})
    if dupes:
        sys.exit(f"Duplicate {what}: {dupes}")


def load_classes(registry: Path) -> dict:
    data = json.loads(registry.read_text())
    return {k: v for k, v in data.items() if k != "_meta"}


def load_datasets(dataset_map: Path) -> dict[str, list[str]]:
    """Return {representation arm: [dataset names]} for datasets that exist."""
    datasets: dict[str, list[str]] = {arm: [] for arm in REPRESENTATION_ARM.values()}
    for modality in json.loads(dataset_map.read_text()).values():
        for representation, info in modality.items():
            if info.get("exists") and info.get("name"):
                datasets[REPRESENTATION_ARM[representation]].append(info["name"])
    check_dir_names([n for names in datasets.values() for n in names], "dataset names")
    return datasets


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("model_class", nargs="?", help="model class key in the registry")
    ap.add_argument("--list", action="store_true", help="list model classes and exit")
    ap.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    ap.add_argument("--dataset-map", type=Path, default=DEFAULT_DATASET_MAP)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--gitkeep", action="store_true",
                    help="add a .gitkeep so git tracks the empty directories")
    args = ap.parse_args()

    classes = load_classes(args.registry)
    if args.list:
        for name, cls in classes.items():
            print(f"{name:<12} {cls['type']:<7} {cls['n_models']} models")
        return
    if args.model_class is None:
        ap.error("model_class is required (use --list to see the choices)")
    if args.model_class not in classes:
        sys.exit(f"Unknown model class {args.model_class!r}; choose from: {', '.join(classes)}")
    check_dir_names([args.model_class], "model class")

    models = classes[args.model_class]["models"]
    check_dir_names([m["model_name"] for m in models.values()], "model names")
    datasets = load_datasets(args.dataset_map)

    leaves = []
    for model in models.values():
        for arm in model["design"]["representation_arms"]:
            for dataset in datasets[arm]:
                leaves.append(HERE / args.model_class / model["model_name"] / dataset)

    created = 0
    for path in leaves:
        if not path.exists():
            created += 1
            if not args.dry_run:
                path.mkdir(parents=True)
        if args.gitkeep and not args.dry_run:
            (path / ".gitkeep").touch()

    verb = "Would create" if args.dry_run else "Created"
    print(f"{args.model_class}: {len(models)} models, {len(leaves)} dataset directories "
          f"under {HERE / args.model_class}")
    print(f"{verb} {created}; {len(leaves) - created} already existed")


if __name__ == "__main__":
    main()
