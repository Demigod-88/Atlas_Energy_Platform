select * from {{ source('atlas_stg', 'stg_daily_operations_report') }}
