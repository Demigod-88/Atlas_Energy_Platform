select * from {{ source('atlas_stg', 'stg_actual_spend') }}
