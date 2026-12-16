select * from {{ source('atlas_stg', 'rig_engine_health_index') }}
