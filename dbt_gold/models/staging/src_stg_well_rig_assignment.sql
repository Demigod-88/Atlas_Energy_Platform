select * from {{ source('atlas_stg', 'stg_well_rig_assignment') }}
