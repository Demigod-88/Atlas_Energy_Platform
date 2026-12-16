{{ config(materialized='external', location=silver_location('intermediate','quarantine_daily_report'), format='parquet', options={'compression':'zstd'}) }}
with checked as (
    select r.*,
           case
             when w.well_id is null then 'UNKNOWN_WELL'
             when p.phase_code is null then 'UNKNOWN_PHASE'
             when activity_hours is null then 'MISSING_ACTIVITY_HOURS'
             when activity_hours < 0 or activity_hours > 24 then 'ACTIVITY_HOURS_OUT_OF_RANGE'
             when report_type not in ('DDR','DCR') then 'INVALID_REPORT_TYPE'
             else null
           end as reason_code
    from {{ ref('stg_daily_operations_report') }} r
    left join {{ ref('stg_well_master') }} w using (well_id)
    left join {{ ref('stg_phase_catalog') }} p using (phase_code)
)
select * from checked where reason_code is not null
