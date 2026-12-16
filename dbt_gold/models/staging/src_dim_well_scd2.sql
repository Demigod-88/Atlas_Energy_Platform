select * from {{ source('atlas_stg', 'dim_well_scd2') }}
