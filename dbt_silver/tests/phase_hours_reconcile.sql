select *
from {{ ref('phase_actual_reconciliation') }}
where not is_reconciled
