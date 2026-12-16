select * from {{ source('atlas_stg', 'stg_hse_incidents') }}
