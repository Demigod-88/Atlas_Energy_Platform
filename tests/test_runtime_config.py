from pathlib import Path

from scripts import runtime_config


def test_shared_platform_defaults_to_sibling_platform_repo():
    assert runtime_config.PLATFORM_ROOT == runtime_config.REPO_ROOT.parent / "platform"


def test_default_lake_and_duckdb_paths_use_shared_platform(monkeypatch):
    monkeypatch.delenv("ATLAS_LAKE_ROOT", raising=False)
    monkeypatch.delenv("ATLAS_DUCKDB", raising=False)
    assert runtime_config.lake_root() == runtime_config.PLATFORM_ROOT / "data" / "lake" / "atlas"
    assert runtime_config.duckdb_path() == runtime_config.PLATFORM_ROOT / "data" / "duckdb" / "atlas.duckdb"


def test_relative_paths_resolve_from_project_root(monkeypatch):
    monkeypatch.setenv("ATLAS_LAKE_ROOT", "../platform/data/lake/atlas")
    monkeypatch.setenv("ATLAS_DUCKDB", "../platform/data/duckdb/atlas.duckdb")
    assert runtime_config.lake_root() == runtime_config.PLATFORM_ROOT / "data" / "lake" / "atlas"
    assert runtime_config.duckdb_path() == runtime_config.PLATFORM_ROOT / "data" / "duckdb" / "atlas.duckdb"
