select * from {{ source('atlas_stg', 'phase_actual_reconciliation') }}
