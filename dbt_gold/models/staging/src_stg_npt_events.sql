select * from {{ source('atlas_stg', 'stg_npt_events') }}
