select * from {{ source('atlas_stg', 'stg_xwalk_equipment_source') }}
