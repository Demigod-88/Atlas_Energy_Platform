"""Shared local runtime settings; secrets are read but never printed."""
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
# The shared services and their persistent data live in the sibling platform repo.
PLATFORM_ROOT = REPO_ROOT.parent / "platform"


def load_local_env():
    values = {}
    for path in (REPO_ROOT / ".env", PLATFORM_ROOT / ".env"):
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.lstrip().startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    values.update({k: v for k, v in os.environ.items() if k.startswith(("PG_", "ATLAS_"))})
    return values


def pg_kwargs():
    env = load_local_env()
    return {
        "host": env.get("PG_HOST") or "localhost",
        "port": int(env.get("PG_PORT") or "5432"),
        "user": env.get("PG_USER") or "de_user",
        "password": env.get("PG_PASSWORD") or "",
        "dbname": env.get("ATLAS_DB") or "atlas",
        "connect_timeout": 10,
    }


def _configured_path(value, default):
    path = Path(value).expanduser() if value else Path(default)
    if not path.is_absolute():
        path = REPO_ROOT / path
    return path.resolve()


def lake_root():
    env = load_local_env()
    return _configured_path(env.get("ATLAS_LAKE_ROOT"), PLATFORM_ROOT / "data" / "lake" / "atlas")


def duckdb_path():
    env = load_local_env()
    return _configured_path(env.get("ATLAS_DUCKDB"), PLATFORM_ROOT / "data" / "duckdb" / "atlas.duckdb")
