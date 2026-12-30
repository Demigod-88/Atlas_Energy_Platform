# M1 evidence: data universe and Bronze

## Scope

M1A created the deterministic synthetic campaign universe. M1B loaded WellOps and CMMS tables and ingested raw and synthetic sources into Bronze.

## Evidence

- `generator-results.txt`: current full repository test run, including generator and streaming tests.
- `dataset-inventory.md`: snapshot of the dataset inventory and known source checks.
- `bronze-ingestion.md`: current Bronze file and row inventory, plus the recorded idempotency result.
- `synthetic-samples/`: first five rows from generated well, campaign and phase Parquet tables.
- Source specification: `docs/SYNTHETIC_DATA_SPEC.md`.
- Source inventory: `docs/DATASET_INVENTORY.md`.
- Detailed historical implementation record: `docs/BUILD_LOG.md`, Sessions 4 and 5.

## Photo status

`screenshots/m1-bronze-inventory.png` is a genuine desktop capture of the M1 Bronze inventory and source-check evidence view. The view includes the recorded ingestion/idempotency figures and source limitations. Historical figures remain labelled as historical; this screenshot is a view of the saved evidence, not a new ingestion run.

## Historical acceptance evidence

Session 4 recorded 83 generator tests passing and a seeded build of 30 Parquet tables. Session 5 recorded 211,502 rows loaded into 17 OLTP tables, 1,152 Bronze Parquet files containing 33,395,880 rows, and a repeat ingestion that wrote zero files and skipped all 1,152 existing batches.

## Qualification

The active lake is the shared local filesystem at `C:\Users\DEMIGOD\Github\data\lake\atlas`, not MinIO. Synthetic data is fictional. D15 uses a generic BOM because private equipment schematics and the equipment list are not present in this checkout.
