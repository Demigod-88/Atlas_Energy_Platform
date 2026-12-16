{{ config(materialized='external', location=silver_location('staging','stg_phase_execution'), format='parquet', options={'compression':'zstd'}) }}
select
    cast(phase_execution_id as varchar) as phase_execution_id,
    cast(well_id as varchar) as well_id,
    upper(trim(cast(phase_code as varchar))) as phase_code,
    cast(drillship_id as varchar) as drillship_id,
    lower(trim(cast(status as varchar))) as status,
    cast(actual_start_ts as timestamp) as actual_start_ts_utc,
    cast(actual_end_ts as timestamp) as actual_end_ts_utc,
    cast(actual_hours as decimal(12,2)) as actual_hours,
    cast(npt_hours as decimal(12,2)) as npt_hours,
    cast(last_updated_ts as timestamp) as last_updated_ts_utc
from {{ source('bronze','phase_execution') }}
qualify row_number() over (partition by well_id, phase_code order by last_updated_ts desc, batch_id desc) = 1
