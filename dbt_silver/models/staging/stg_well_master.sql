{{ config(materialized='external', location=silver_location('staging','stg_well_master'), format='parquet', options={'compression':'zstd'}) }}
select
    cast(well_id as varchar) as well_id,
    cast(field_id as varchar) as field_id,
    cast(campaign_id as varchar) as campaign_id,
    cast(sequence_in_campaign as integer) as sequence_in_campaign,
    cast(well_name as varchar) as well_name,
    upper(trim(cast(well_type as varchar))) as well_type,
    upper(trim(cast(completion_design as varchar))) as completion_design,
    cast(zone_count as integer) as zone_count,
    cast(target_depth_m as integer) as target_depth_m,
    cast(planned_first_rate_date as date) as planned_first_rate_date,
    cast(actual_first_rate_date as date) as actual_first_rate_date,
    cast(planned_initial_rate as decimal(18,3)) as planned_initial_rate,
    cast(rate_unit as varchar) as rate_unit,
    lower(trim(cast(status as varchar))) as status
from {{ source('bronze','well_master') }}
qualify row_number() over (partition by well_id order by ingest_ts desc, batch_id desc) = 1
