# M4 evidence: streaming and CDC

## Scope

M4 adds Kafka topics, Debezium CDC for four operational tables, campaign replay, sensor replay, Spark Structured Streaming alert jobs and dead-letter handling.

## Evidence

- `replay-results.md`: recorded campaign, 3W and engine replay outcomes.
- `test-results.txt`: current full pytest result, including streaming tests.
- `connector-status-live.txt`: live connector and task status captured 2026-12-29.
- `screenshots/m4-kafka-connect-live-connectors.png`: browser capture of the live Kafka Connect `/connectors` endpoint, showing the registered `atlas-wellops-cmms` connector.
- `screenshots/m4-kafka-connect-task-status.png`: formatted browser capture of the live `/connectors/atlas-wellops-cmms/status` response. Both connector state and task 0 state were `RUNNING`; captured 2026-12-29 12:51:44 local PC time.
- `docs/BUILD_LOG.md`, Session 11: detailed implementation and historical end-to-end verification.
- `streaming/README.md`: setup, replay commands and operational behaviour.

## Verification

The fresh status endpoint returned connector `atlas-wellops-cmms` in `RUNNING` state and task 0 in `RUNNING` state on worker `172.23.0.5:8083`, version `3.5.2.Final`.

## Qualification

The replay outcomes are historical execution results from 2026-12-15. The current status capture verifies connector/task health only. It does not prove a fresh end-to-end source-to-sink replay. No replay was triggered because it writes to Kafka and the operational database.
