# M2 evidence: Silver

## Scope

M2 builds the DuckDB/dbt Silver layer from Bronze, applies standardisation, deduplication, crosswalk conformance, SCD2 history, quarantine and derived operational models, then publishes the resulting tables to Postgres.

## Evidence

- `dbt-build-results.md`: historical complete dbt build results from Session 6.
- `rebuild-verification.md`: historical deterministic rebuild check.
- `dq-results.md`: persisted data-quality and publication evidence.
- `current-test-rerun.txt`: fresh dbt Core 1.12.8 data-test results from 2026-12-28.
- `../m1/bronze-ingestion.md`: Bronze input inventory.
- `docs/BUILD_LOG.md`, Session 6: full build, repeat-build and publication details.
- `dbt_silver/target/run_results.json` and `dbt_gold/target/run_results.json`: current test execution artifacts.

## Photo status

`screenshots/m2-dbt-test-verification.png` is a genuine desktop capture of the saved fresh dbt Core 1.12.8 test rerun and deterministic rebuild record. It shows 20/20 Silver and 72/72 Gold data tests passing. The rebuild details are explicitly identified as historical, not a new rebuild.

## Verification status

The original full Silver build and repeat-build verification are recorded in Session 6. The fresh test rerun passed all 20 Silver and 72 Gold data tests. The dbt Core 1.12.8 executable was selected explicitly because the default `dbt` command resolves to dbt 2.0.20, which does not support this project's Postgres adapter.

## Qualification

The active lake uses the shared local filesystem rather than MinIO. No claim is made that M2 currently runs on a cloud object store.
