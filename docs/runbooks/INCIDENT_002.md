# INCIDENT_002: CDC connector stall (partial drill)

## How it happened
The Debezium connector `atlas-wellops-cmms` was paused on purpose, then one synthetic
`wellops.daily_report` row (DRILL-0001) was inserted. The change could not reach Kafka.

## Detection
The freshness check marked the connector stale. Reconciliation
`daily_report_to_gold_row_count` failed by one row. The check was run by hand.

## Recovery
Resume the connector, confirm DRILL-0001 arrives on `atlas.wellops.daily_report`,
delete the row, re-run freshness and reconciliation, then resolve the incident.
Commands: `python -m scripts.drill_cdc_incident resume` and `close`.

## Design changes
- Done: the freshness row keeps the last healthy time and shows the outage in seconds.
- Planned: alert on a stalled connector and measure CDC lag separately.

## Not covered
No live campaign replay and no CDC lag measurement, so FR-37 is only partly met.
