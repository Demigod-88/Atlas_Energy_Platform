"""Pure event and alert transformations shared by replay and streaming jobs."""

from __future__ import annotations

import hashlib
import json
import math
from datetime import UTC, datetime
from typing import Any


def iso_timestamp(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def event_envelope(
    *,
    source: str,
    source_ts: datetime,
    entity_id: str,
    payload: dict[str, Any],
    sequence: int | None = None,
) -> dict[str, Any]:
    key = f"{source}|{entity_id}|{iso_timestamp(source_ts)}|{sequence or 0}"
    event_id = hashlib.sha256(key.encode("utf-8")).hexdigest()
    return {
        "event_id": event_id,
        "source_ts": iso_timestamp(source_ts),
        "ingest_ts": iso_timestamp(datetime.now(UTC)),
        "entity_id": entity_id,
        "payload": payload,
    }


def json_safe(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, datetime):
        return iso_timestamp(value)
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    if hasattr(value, "item"):
        return json_safe(value.item())
    return value


def encode_event(event: dict[str, Any]) -> str:
    return json.dumps(json_safe(event), separators=(",", ":"), sort_keys=True)


def parse_event(raw: str) -> dict[str, Any]:
    event = json.loads(raw)
    required = {"event_id", "source_ts", "ingest_ts", "entity_id", "payload"}
    missing = required - event.keys()
    if missing:
        raise ValueError(f"missing envelope fields: {', '.join(sorted(missing))}")
    if not isinstance(event["payload"], dict):
        raise TypeError("payload must be an object")
    return event


def campaign_phase_alert(
    *,
    phase_execution_id: str,
    well_id: str,
    phase_code: str,
    actual_hours: float,
    planned_hours_p90: float,
    event_ts: datetime,
) -> dict[str, Any]:
    overrun = actual_hours - planned_hours_p90
    return {
        "alert_id": f"campaign-p90:{phase_execution_id}:{planned_hours_p90}",
        "alert_type": "campaign_phase_p90",
        "entity_id": well_id,
        "severity": "critical" if overrun >= planned_hours_p90 * 0.25 else "warning",
        "event_ts": event_ts,
        "details": {
            "phase_execution_id": phase_execution_id,
            "phase_code": phase_code,
            "actual_hours": actual_hours,
            "planned_hours_p90": planned_hours_p90,
            "overrun_hours": overrun,
        },
    }


def npt_alert(
    *,
    npt_id: str,
    well_id: str,
    phase_code: str,
    hours: float,
    cause_category: str,
    event_ts: datetime,
) -> dict[str, Any]:
    return {
        "alert_id": f"npt:{npt_id}",
        "alert_type": "campaign_npt",
        "entity_id": well_id,
        "severity": "critical" if hours >= 24 else "warning",
        "event_ts": event_ts,
        "details": {
            "npt_id": npt_id,
            "phase_code": phase_code,
            "hours": hours,
            "cause_category": cause_category,
        },
    }


def well_anomaly_alert(
    *,
    event_id: str,
    well_id: str,
    source_instance: str,
    source_ts: datetime,
    pressure: float,
    temperature: float,
    well_event_key: str | None,
    label_window_end_ts: datetime | None,
) -> dict[str, Any]:
    lead_minutes = None
    if label_window_end_ts is not None:
        lead_minutes = (label_window_end_ts - source_ts).total_seconds() / 60
    details = {
        "source_event_id": event_id,
        "source_instance": source_instance,
        "downhole_pressure": pressure,
        "tubing_temperature": temperature,
    }
    if well_event_key is not None:
        details["well_event_key"] = well_event_key
    if lead_minutes is not None:
        details["detection_lead_time_minutes"] = lead_minutes
    return {
        "alert_id": f"well-anomaly:{well_id}:{source_ts.isoformat()}",
        "alert_type": "well_anomaly",
        "entity_id": well_id,
        "severity": "warning",
        "event_ts": source_ts,
        "details": details,
    }


def engine_rul_alert(
    *,
    event_id: str,
    equipment_id: str,
    drillship_id: str,
    source_unit: int,
    cycle: int,
    predicted_rul_cycles: float,
    health_index: float,
    source_ts: datetime,
) -> dict[str, Any]:
    return {
        "alert_id": f"engine-rul:{equipment_id}:{source_unit}:{cycle}",
        "alert_type": "rig_engine_rul",
        "entity_id": equipment_id,
        "severity": "critical" if predicted_rul_cycles < 10 else "warning",
        "event_ts": source_ts,
        "details": {
            "source_event_id": event_id,
            "drillship_id": drillship_id,
            "source_unit": source_unit,
            "cycle": cycle,
            "predicted_rul_cycles": predicted_rul_cycles,
            "health_index": health_index,
        },
    }
