select
    work_order_id,
    equipment_id,
    drillship_id,
    technician_id,
    fault_code_id,
    linked_npt_id,
    opened_at_utc::date as opened_date,
    closed_at_utc::date as closed_date,
    wo_type,
    priority,
    status,
    extract(epoch from (closed_at_utc - opened_at_utc))
    / 3600.0 as duration_hours,
    (closed_at_utc is null) as backlog_flag
from {{ ref('src_stg_work_orders') }}
