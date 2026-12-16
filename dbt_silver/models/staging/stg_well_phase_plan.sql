{{ config(materialized='external', location=silver_location('staging','stg_well_phase_plan'), format='parquet', options={'compression':'zstd'}) }}
select
    cast(well_id as varchar) as well_id,
    upper(trim(cast(phase_code as varchar))) as phase_code,
    cast(planned_hours_p10 as decimal(12,2)) as planned_hours_p10,
    cast(planned_hours_p50 as decimal(12,2)) as planned_hours_p50,
    cast(planned_hours_p90 as decimal(12,2)) as planned_hours_p90,
    cast(planned_start_ts as timestamp) as planned_start_ts_utc,
    cast(planned_end_ts as timestamp) as planned_end_ts_utc,
    cast(planned_drillship_id as varchar) as planned_drillship_id,
    cast(plan_version as integer) as plan_version
from {{ source('bronze','well_phase_plan') }}
qualify row_number() over (partition by well_id, phase_code, plan_version order by ingest_ts desc) = 1
