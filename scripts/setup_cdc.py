"""Configure the Atlas Debezium Postgres connector."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

from scripts.runtime_config import load_local_env


def connector_config() -> dict:
    env = load_local_env()
    return {
        "connector.class": "io.debezium.connector.postgresql.PostgresConnector",
        "tasks.max": "1",
        "database.hostname": env.get("PG_DOCKER_HOST") or "host.docker.internal",
        "database.port": env.get("PG_DOCKER_PORT") or "5432",
        "database.user": env.get("PG_USER") or "de_user",
        "database.password": env.get("PG_PASSWORD") or "",
        "database.dbname": env.get("ATLAS_DB") or "atlas",
        "topic.prefix": "atlas",
        "table.include.list": (
            "wellops.phase_execution,"
            "wellops.daily_report,"
            "wellops.npt_event,"
            "cmms.work_orders"
        ),
        "column.exclude.list": "",
        "plugin.name": "pgoutput",
        "slot.name": "atlas_debezium",
        "publication.name": "atlas_publication",
        "publication.autocreate.mode": "filtered",
        "snapshot.mode": "initial",
        "tombstones.on.delete": "false",
        "decimal.handling.mode": "string",
        "time.precision.mode": "adaptive",
        "heartbeat.interval.ms": "10000",
        "key.converter": "org.apache.kafka.connect.json.JsonConverter",
        "key.converter.schemas.enable": "false",
        "value.converter": "org.apache.kafka.connect.json.JsonConverter",
        "value.converter.schemas.enable": "false",
    }


def _request(url: str, method: str, payload: dict | None = None):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read().decode("utf-8")
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8")
        raise RuntimeError(f"{method} {url} failed ({exc.code}): {detail}") from exc


def main() -> None:
    base_url = os.getenv("KAFKA_CONNECT_URL", "http://localhost:8083")
    connector = "atlas-wellops-cmms"
    config = connector_config()
    _request(
        f"{base_url}/connectors/{connector}/config",
        "PUT",
        config,
    )
    status = _request(f"{base_url}/connectors/{connector}/status", "GET")
    state = status.get("connector", {}).get("state")
    tasks = [task.get("state") for task in status.get("tasks", [])]
    if state != "RUNNING" or any(task != "RUNNING" for task in tasks):
        raise RuntimeError(f"connector not healthy: {status}")
    print(f"Debezium connector {connector} is running.")


if __name__ == "__main__":
    main()
