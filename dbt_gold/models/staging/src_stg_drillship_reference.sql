select * from {{ source('atlas_stg', 'stg_drillship_reference') }}
