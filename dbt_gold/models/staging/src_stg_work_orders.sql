select * from {{ source('atlas_stg', 'stg_work_orders') }}
