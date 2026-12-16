select
    incident_id,
    field_id,
    well_id,
    drillship_id,
    phase_code,
    incident_date,
    category as hse_category,
    severity,
    hours_lost,
    recordable_flag
from {{ ref('src_stg_hse_incidents') }}
