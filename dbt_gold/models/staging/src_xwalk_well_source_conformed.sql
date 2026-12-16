select * from {{ source('atlas_stg', 'xwalk_well_source_conformed') }}
