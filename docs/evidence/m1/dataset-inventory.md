# M1 dataset inventory evidence

**Source:** `docs/DATASET_INVENTORY.md` (existing inventory report).

## Recorded source checks

| Check | Result |
| --- | --- |
| Brent covers 2015-01-01 through 2025-12-31 | PASS |
| Volve production workbook present | PASS |
| Volve daily drilling reports present | PASS, 1,759 XML files |
| 3W schema consistent across class folders | PASS |
| 3W signal T-JUS-CKGL | FAIL, absent from source |
| C-MAPSS RUL files | FAIL, not supplied; RUL is derived from training data |

The inventory records 9,942 Brent rows, 40 distinct real 3W WELL instances, and all eight C-MAPSS train/test files. The failed checks are retained as explicit source limitations, not hidden.
