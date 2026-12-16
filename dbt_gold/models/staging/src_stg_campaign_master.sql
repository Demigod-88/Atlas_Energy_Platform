select * from {{ source('atlas_stg', 'stg_campaign_master') }}
