# M5 evidence index

Evidence captured from the local Atlas environment.

| Evidence | Description |
| --- | --- |
| `docker-health.txt` | Airflow, Kafka, Kafka Connect and Spark container status snapshot |
| `kafka-topics.txt` | Atlas topic inventory |
| `debezium-status.json` | Debezium connector and task state snapshot |
| `airflow-dags.txt` | Parsed Atlas DAGs |
| `airflow-import-errors.txt` | Airflow DAG import error check |
| `airflow-run.txt` | Successful scheduled and manual observability DAG runs |
| `freshness-injected.txt` | Monitor output during Orion West silent-feed fault injection |
| `freshness-recovered.txt` | Monitor output after clearing the injection |
| `reconciliation.txt` | Cross-layer and invariant check results |
| `incident-record.txt` | Persisted incident timeline and alert evidence |
| `test-results.txt` | Lint, tests and DAG validation |
| `screenshots/m5-airflow-home.png` | Airflow home capture: 55 successful, 0 failed DAG runs; Triggerer indicator is red in this historical UI capture |
| `screenshots/m5-airflow-component-health.png` | Live Airflow `/api/v2/monitor/health` response captured 2026-12-29 12:51:48 local PC time |

## Component health qualification

The live health endpoint reports MetaDatabase, Scheduler and DAG Processor as `healthy`. Triggerer status and heartbeat are `null`. The current Compose deployment does not define a Triggerer service and the current Atlas DAGs do not use deferrable operators. Therefore the Triggerer is unconfigured, not a failed running service. The earlier Airflow home screenshot displays a red Triggerer indicator; the live health response clarifies this configuration state.

## Incident qualification

The Orion West incident is an explicit watermark fault injection. It does not mutate WellOps source data. The recorded detection and recovery timings are controlled test timings, not a real upstream outage duration.
