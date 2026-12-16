select * from {{ source('atlas_stg', 'stg_integrity_inspections') }}
