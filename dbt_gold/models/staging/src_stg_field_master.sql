select * from {{ source('atlas_stg', 'stg_field_master') }}
