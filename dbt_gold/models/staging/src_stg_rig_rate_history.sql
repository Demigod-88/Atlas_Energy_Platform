select * from {{ source('atlas_stg', 'stg_rig_rate_history') }}
