select * from {{ source('atlas_stg', 'stg_well_rate_daily') }}
