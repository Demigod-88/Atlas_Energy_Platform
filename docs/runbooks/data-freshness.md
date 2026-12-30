# Data freshness runbook

## Trigger
An `obs.freshness` row has status `stale`, or its event-time lag exceeds the configured interval. For each field, the M5 monitor compares the latest daily-report date with that field's latest campaign actual end date. It checks Debezium connector/task health separately.

## Triage
1. Identify the source and field in `obs.freshness`.
2. Compare the field watermark with that field's latest campaign actual end date.
3. Check Airflow runs in `obs.pipeline_runs`.
4. Check Debezium connector and task state at `http://localhost:8083/connectors/atlas-wellops-cmms/status`.
5. Check Kafka topic activity and consumer/connector logs. Do not treat connector health as proof of fresh business events.

## Recovery
Restore the upstream feed or connector, replay the missing interval, verify CDC records, then rebuild affected Silver and Gold layers. Never fill a gap with a last-known value without marking it stale.

## Evidence
Save the monitor output, connector status, relevant pipeline runs, reconciliation results, and incident timeline under `docs/evidence/m5/`.
