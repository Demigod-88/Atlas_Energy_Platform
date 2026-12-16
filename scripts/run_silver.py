"""Prepare source views and run the complete DuckDB/dbt Silver build."""
import json
import os
import shutil
import subprocess

from scripts.prepare_silver import main as prepare
from scripts.runtime_config import REPO_ROOT, duckdb_path, lake_root, load_local_env


def main():
    env = load_local_env()
    env["ATLAS_DUCKDB"] = duckdb_path().resolve().as_posix()
    env["ATLAS_LAKE_ROOT"] = lake_root().resolve().as_posix()
    # Keep the multi-million-row sensor aggregation within shared-machine RAM.
    env["DBT_THREADS"] = "1"
    os.environ.update(env)
    for layer in ("staging", "intermediate", "marts", "quarantine"):
        (lake_root() / "silver" / layer).mkdir(parents=True, exist_ok=True)
    prepare()
    dbt_executable = shutil.which("dbt")
    if not dbt_executable:
        raise RuntimeError("dbt is not installed; install requirements.txt first")
    subprocess.run([
        dbt_executable, "build",
        "--project-dir", str(REPO_ROOT / "dbt_silver"),
        "--profiles-dir", str(REPO_ROOT / "dbt_silver"),
        "--target", "local",
    ], cwd=REPO_ROOT, env=os.environ.copy(), check=True)
    _normalize_empty_external_models()


def _normalize_empty_external_models():
    """Write true zero-row Parquet files for empty dbt external models."""
    import duckdb

    from scripts.runtime_config import duckdb_path

    manifest_path = REPO_ROOT / "dbt_silver" / "target" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    con = duckdb.connect(str(duckdb_path()))
    for node in manifest["nodes"].values():
        if node.get("resource_type") != "model" or node.get("package_name") != "atlas_silver":
            continue
        name, schema = node["name"], node["schema"]
        relation = f'"{schema}"."{name}"'
        count = con.execute(f"select count(*) from {relation}").fetchone()[0]
        if count:
            continue
        layer = schema.removeprefix("main_")
        target = lake_root() / "silver" / layer / f"{name}.parquet"
        target.parent.mkdir(parents=True, exist_ok=True)
        con.execute(
            f"COPY (SELECT * FROM {relation}) TO ? (FORMAT PARQUET, COMPRESSION ZSTD)",
            [str(target)],
        )
    con.close()


if __name__ == "__main__":
    main()
