"""Verify a full Silver rebuild reproduces the same rows and values from Bronze."""
import json
import subprocess
import sys

import duckdb

from scripts.runtime_config import REPO_ROOT, duckdb_path


def _models():
    manifest = json.loads((REPO_ROOT / "dbt_silver" / "target" / "manifest.json").read_text(encoding="utf-8"))
    return sorted((n["schema"], n["name"]) for n in manifest["nodes"].values()
                  if n.get("resource_type") == "model" and n.get("package_name") == "atlas_silver")


def _signatures():
    con = duckdb.connect(str(duckdb_path()))
    values = {}
    for schema, name in _models():
        relation = f'"{schema}"."{name}"'
        count, row_hash = con.execute(
            f"select count(*), coalesce(sum(hash(to_json(t))), 0) from {relation} t"
        ).fetchone()
        values[f"{schema}.{name}"] = (count, int(row_hash))
    con.close()
    return values


def main():
    before = _signatures()
    result = subprocess.run([sys.executable, "-m", "scripts.run_silver"],
                            cwd=REPO_ROOT, text=True, capture_output=True, check=False)
    if result.returncode:
        print(result.stdout[-3000:])
        print(result.stderr[-3000:])
        raise SystemExit(result.returncode)
    after = _signatures()
    changed = [name for name in before if before[name] != after.get(name)]
    if changed:
        raise SystemExit("Silver rebuild changed model contents: " + ", ".join(changed))
    print(f"Silver rebuild reproduced {len(after)} models with matching row counts and row-value hashes.")


if __name__ == "__main__":
    main()
