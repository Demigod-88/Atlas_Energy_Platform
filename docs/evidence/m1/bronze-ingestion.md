# M1 Bronze ingestion evidence

**Fresh inventory checked:** 2026-12-28

| Measure | Result |
| --- | ---: |
| Bronze dataset folders | 34 |
| Parquet files | 1,152 |
| Rows across Bronze Parquet files | 33,395,880 |
| OLTP tables loaded (historical Session 5) | 17 |
| OLTP rows loaded (historical Session 5) | 211,502 |
| Repeat ingestion writes (historical Session 5) | 0 |
| Existing batches skipped (historical Session 5) | 1,152 |

The current inventory was read from the shared lake path configured by `scripts/runtime_config.py`. The historical idempotency test is recorded in `docs/BUILD_LOG.md`, Session 5. The original command output was not separately retained as a standalone file at the time, so the historical result is identified as a build-log record rather than a newly captured terminal transcript.

Bronze files carry `ingest_ts`, `source_file`, and content-derived `batch_id` metadata, as implemented in `scripts/atlas_bronze_batch.py`.
