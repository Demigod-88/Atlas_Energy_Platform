{{ config(materialized='external', location=silver_location('intermediate','phase_actual_reconciliation'), format='parquet', options={'compression':'zstd'}) }}
with reports as (
    select well_id, phase_code, sum(activity_hours) as daily_report_hours,
           count(*) as report_line_count
    from {{ ref('stg_daily_operations_report') }}
    group by well_id, phase_code
)
select e.well_id, e.phase_code, e.actual_hours,
       coalesce(r.daily_report_hours, 0)::decimal(12,2) as daily_report_hours,
       (coalesce(r.daily_report_hours, 0) - e.actual_hours)::decimal(12,2) as hours_difference,
       coalesce(r.report_line_count, 0) as report_line_count,
       abs(coalesce(r.daily_report_hours, 0) - e.actual_hours) <= 0.5 as is_reconciled
from {{ ref('stg_phase_execution') }} e
left join reports r using (well_id, phase_code)
