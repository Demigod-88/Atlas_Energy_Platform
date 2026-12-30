# M2 data quality and publication evidence

**Historical run:** 2026-12-06, Build Log Session 6.

- Phase-hour reconciliation covered 3,504 phases with no differences.
- Six Silver data-quality checks were persisted to `obs.dq_results`.
- All six checks had status `pass`.
- `atlas_publish_stg` completed successfully.
- 37 Silver tables and 2,508,781 rows were published to Postgres `stg`.
- Quarantine contained zero rows in the recorded run.

The complete details and decisions are in `docs/BUILD_LOG.md`, Session 6.
