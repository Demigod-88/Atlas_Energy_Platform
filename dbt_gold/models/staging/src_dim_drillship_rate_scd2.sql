select * from {{ source('atlas_stg', 'dim_drillship_rate_scd2') }}
