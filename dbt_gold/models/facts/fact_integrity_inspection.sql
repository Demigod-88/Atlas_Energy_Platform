select
    inspection_id,
    well_id,
    inspection_date,
    due_date,
    inspection_type,
    result,
    (due_date < current_date and result not in ('passed', 'pass'))
        as overdue_flag
from {{ ref('src_stg_integrity_inspections') }}
