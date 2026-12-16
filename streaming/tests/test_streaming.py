from datetime import UTC, datetime, timedelta

import pytest

from streaming.logic import (
    campaign_phase_alert,
    encode_event,
    engine_rul_alert,
    event_envelope,
    npt_alert,
    parse_event,
    well_anomaly_alert,
)


def test_event_envelope_round_trip_and_deterministic_id():
    ts = datetime(2026, 1, 1, tzinfo=UTC)
    event = event_envelope(
        source="3w",
        source_ts=ts,
        entity_id="W0001",
        payload={"P-PDG": 100.0},
        sequence=1,
    )
    assert parse_event(encode_event(event)) == event
    assert event["event_id"] == event_envelope(
        source="3w",
        source_ts=ts,
        entity_id="W0001",
        payload={"P-PDG": 100.0},
        sequence=1,
    )["event_id"]


def test_malformed_event_has_explicit_error():
    with pytest.raises(ValueError, match="missing envelope fields"):
        parse_event('{"event_id":"x"}')


def test_campaign_p90_alert_requires_overrun_and_has_stable_id():
    ts = datetime(2026, 1, 1, tzinfo=UTC)
    alert = campaign_phase_alert(
        phase_execution_id="PE-W0001-DRL-01",
        well_id="W0001",
        phase_code="DRL-01",
        actual_hours=70,
        planned_hours_p90=60,
        event_ts=ts,
    )
    assert alert["alert_id"] == "campaign-p90:PE-W0001-DRL-01:60"
    assert alert["details"]["overrun_hours"] == 10
    assert alert["severity"] == "warning"


def test_npt_alert_severity_uses_operational_threshold():
    alert = npt_alert(
        npt_id="NPT-1",
        well_id="W0001",
        phase_code="DRL-01",
        hours=24,
        cause_category="equipment failure",
        event_ts=datetime(2026, 1, 1, tzinfo=UTC),
    )
    assert alert["severity"] == "critical"


def test_well_alert_measures_lead_to_label_window_end():
    detected = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
    alert = well_anomaly_alert(
        event_id="evt-1",
        well_id="W0001",
        source_instance="WELL-00001",
        source_ts=detected,
        pressure=100,
        temperature=120,
        well_event_key="key",
        label_window_end_ts=detected + timedelta(minutes=1),
    )
    assert alert["details"]["detection_lead_time_minutes"] == 1


def test_engine_alert_is_critical_below_ten_cycles():
    alert = engine_rul_alert(
        event_id="evt-2",
        equipment_id="DS-01-ENG1",
        drillship_id="DS-01",
        source_unit=9,
        cycle=190,
        predicted_rul_cycles=9,
        health_index=0.1,
        source_ts=datetime(2026, 1, 1, tzinfo=UTC),
    )
    assert alert["severity"] == "critical"
