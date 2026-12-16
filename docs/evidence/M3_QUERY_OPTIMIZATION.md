# M3 query optimization exercise

**Dataset:** dedicated copies of `stg.well_sensor_event_windows`, 1,945,171 rows, in `gold.fact_well_event_optimization` (unpartitioned) and `gold.fact_well_event_partitioned` (year-range partitions for 2022?2024 plus a default partition). These are M3 benchmark artifacts and are not production marts.

**Query:** count event windows in January 2023.

| Layout | Plan | Execution | Read buffers |
| --- | --- | ---: | ---: |
| Heap, no index | Parallel sequential scan | 221.542 ms | 13,897 |
| Heap + BRIN timestamp index | Parallel sequential scan (planner did not choose BRIN) | 213.649 ms | 13,897 |
| Year-range partitioned + BRIN | Partition pruning to 2023 partition, then parallel sequential scan | 99.729 ms | 1,926 |

Partitioning reduced elapsed execution by about 55% and buffer reads by about 86% in this single run. The month is still scanned within the selected year partition, so monthly partitions or tighter BRIN ranges can be explored if this table grows. The BRIN index alone did not materially change the chosen plan for this query. Timings are machine/cache dependent and should not be treated as a benchmark guarantee.

Full text plans are reproducible with `EXPLAIN (ANALYZE, BUFFERS)` on the benchmark query.
