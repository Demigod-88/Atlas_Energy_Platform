select * from {{ source('atlas_stg', 'stg_phase_execution') }}
