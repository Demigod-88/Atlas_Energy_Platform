select * from {{ source('atlas_stg', 'stg_smart_completion_equipment') }}
