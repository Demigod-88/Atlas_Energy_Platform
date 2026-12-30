"""Verify that every DAG in dags/ can be imported (CI check)."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

DAGS_DIR = Path(__file__).resolve().parents[1] / "dags"


def main() -> int:
    try:
        importlib.import_module("airflow")
    except ImportError:
        print("Airflow is not installed in this environment; skipping DAG import check.")
        print("DAGs are exercised in the platform Airflow container.")
        return 0

    if not DAGS_DIR.is_dir():
        print("No dags/ directory found; nothing to check.")
        return 0

    repo_root = DAGS_DIR.parent
    sys.path.insert(0, str(repo_root))

    failures: list[str] = []
    for path in sorted(DAGS_DIR.glob("*.py")):
        if path.name.startswith("_"):
            continue
        module_name = f"dags.{path.stem}"
        try:
            importlib.import_module(module_name)
            print(f"OK   {path.name}")
        except Exception as exc:  # noqa: BLE001 - report any import failure
            print(f"FAIL {path.name}: {exc}")
            failures.append(path.name)

    if failures:
        print(f"\n{len(failures)} DAG file(s) failed to import: {', '.join(failures)}")
        return 1
    print("\nAll DAG files imported successfully.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
