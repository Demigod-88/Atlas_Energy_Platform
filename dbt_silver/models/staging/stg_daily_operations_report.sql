{{ config(materialized='external', location=silver_location('staging','stg_daily_operations_report'), format='parquet', options={'compression':'zstd'}) }}
select
    cast(report_id as varchar) as report_id,
    cast(well_id as varchar) as well_id,
    cast(report_date as date) as report_date,
    upper(trim(cast(phase_code as varchar))) as phase_code,
    upper(trim(cast(report_type as varchar))) as report_type,
    try_cast(depth_md_m as decimal(12,1)) as depth_md_m,
    upper(trim(cast(activity_code as varchar))) as activity_code,
    try_cast(activity_hours as decimal(12,2)) as activity_hours,
    lower(trim(cast(activity_state as varchar))) as activity_state,
    nullif(lower(trim(cast(state_detail as varchar))), '') as state_detail,
    cast(summary_text as varchar) as summary_text
from {{ source('bronze','daily_operations_report') }}
qualify row_number() over (partition by report_id order by ingest_ts desc, batch_id desc) = 1
