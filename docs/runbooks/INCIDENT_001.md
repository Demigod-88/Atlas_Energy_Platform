# INCIDENT_001: Orion West silent feed

## Objective
Prove that the freshness monitor detects a silent Orion West feed without relying on a person noticing missing data.

## Fault injection
The M5 test harness forces the Orion West daily-report watermark three days behind the newest field watermark. This is an observability fault injection. It does not delete, update or corrupt WellOps source rows.

## Detection
Run `python -m scripts.atlas_observability freshness --simulate-orion-west-drop`. The monitor must write a stale row to `obs.freshness`, create a `data_freshness` alert, and create the open incident record in `obs.incidents`.

## Recovery
Run the normal freshness check without the injection flag. Confirm Orion West returns to healthy. Resolve the incident with `python -m scripts.atlas_observability resolve-incident`.

## Validation
Run `python -m scripts.atlas_observability reconcile`. Confirm all cross-layer checks pass. Review detection and resolution durations in `obs.incidents`.

## Recorded test result

- Simulated onset timestamp: 2026-12-28 19:31:26.270 UTC (the harness backdated onset by 120 seconds).
- Monitor detection: 2026-12-28 19:33:26.270 UTC.
- Resolved: 2026-12-28 19:33:32.258 UTC.
- Recorded time-to-detect: 120 seconds.
- Recorded time-to-resolve: 126 seconds.
- Five reconciliation checks passed after recovery.

These are controlled test timings. The test shifts the monitor watermark and does not pause the live CDC connector or alter WellOps source rows.

## Design change
Expose the event-time watermark and lag in `obs.freshness`. Never silently substitute the last known event as current data. The test leaves operational source data unchanged.
