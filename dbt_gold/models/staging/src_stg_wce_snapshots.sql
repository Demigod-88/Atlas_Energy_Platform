select * from {{ source('atlas_stg', 'stg_wce_snapshots') }}
