select
    report_id,
    well_id,
    report_date,
    phase_code,
    report_type,
    activity_code,
    activity_state,
    activity_hours,
    depth_md_m
from {{ ref('src_stg_daily_operations_report') }}
