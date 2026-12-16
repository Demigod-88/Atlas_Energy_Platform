# Dataset inventory (v2)

## Brent

9942 rows, 1987-05-20 to 2026-07-27, null prices 0, non-positive 0

## 3W (class folder x source type)

| folder | type | files | rows |
| --- | --- | --- | --- |
| 0 | WELL | 594 | 12,158,183 |
| 1 | DRAWN | 10 | 547,200 |
| 1 | SIMULATED | 114 | 8,323,113 |
| 1 | WELL | 4 | 236,794 |
| 2 | SIMULATED | 16 | 460,784 |
| 2 | WELL | 22 | 277,001 |
| 3 | SIMULATED | 74 | 4,264,927 |
| 3 | WELL | 32 | 684,352 |
| 4 | WELL | 343 | 3,689,683 |
| 5 | SIMULATED | 439 | 12,862,269 |
| 5 | WELL | 11 | 439,408 |
| 6 | SIMULATED | 215 | 5,804,790 |
| 6 | WELL | 6 | 77,477 |
| 7 | DRAWN | 10 | 2,419,210 |
| 7 | WELL | 36 | 7,864,945 |
| 8 | SIMULATED | 81 | 2,186,920 |
| 8 | WELL | 14 | 4,809,035 |
| 9 | SIMULATED | 150 | 6,845,855 |
| 9 | WELL | 57 | 2,635,372 |

Distinct real WELL instances: 40

## C-MAPSS

| file | rows | cols | units | max cycle |
| --- | --- | --- | --- | --- |
| test_FD001.txt | 13096 | 26 | 100 | 303 |
| test_FD002.txt | 33991 | 26 | 259 | 367 |
| test_FD003.txt | 16596 | 26 | 100 | 475 |
| test_FD004.txt | 41214 | 26 | 248 | 486 |
| train_FD001.txt | 20631 | 26 | 100 | 362 |
| train_FD002.txt | 53759 | 26 | 260 | 378 |
| train_FD003.txt | 24720 | 26 | 100 | 525 |
| train_FD004.txt | 61249 | 26 | 249 | 543 |

## Checks

| check | result | detail |
| --- | --- | --- |
| D23 covers 2015-01-01..2025-12-31 | PASS | 1987-05-20..2026-07-27 |
| D16 Volve production file present | PASS | Volve production data.xlsx |
| D09 Volve DDR present | PASS | 1759 XML files under a 'Daily Drilling Report' folder |
| D18 sensor T-JUS-CKGL exists (dictionary assumes) | FAIL | |
| D18 schema identical across class folders | PASS | 30 columns |
| C-MAPSS RUL files present | FAIL | needed only for test sets |
