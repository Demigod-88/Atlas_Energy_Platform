{{ config(materialized='external', location=silver_location('staging','stg_campaign_master'), format='parquet', options={'compression':'zstd'}) }}
select
    cast(campaign_id as varchar) as campaign_id,
    cast(campaign_name as varchar) as campaign_name,
    cast(field_id as varchar) as field_id,
    cast(primary_drillship_id as varchar) as primary_drillship_id,
    cast(planned_start_date as date) as planned_start_date,
    cast(planned_end_date as date) as planned_end_date,
    try_cast(actual_start_date as date) as actual_start_date,
    try_cast(actual_end_date as date) as actual_end_date,
    cast(planned_well_count as integer) as planned_well_count,
    lower(trim(cast(status as varchar))) as status
from {{ source('bronze','campaign_master') }}
qualify row_number() over (partition by campaign_id order by ingest_ts desc, batch_id desc) = 1
