select * from {{ source('atlas_stg', 'stg_completion_design_catalog') }}
