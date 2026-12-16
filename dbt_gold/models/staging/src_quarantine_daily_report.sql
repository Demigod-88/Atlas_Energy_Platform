select * from {{ source('atlas_stg', 'quarantine_daily_report') }}
