select * from {{ source('atlas_stg', 'dim_equipment_scd2') }}
