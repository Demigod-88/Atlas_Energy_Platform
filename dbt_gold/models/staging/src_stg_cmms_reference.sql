select * from {{ source('atlas_stg', 'stg_cmms_reference') }}
