{{ config(materialized='external', location=silver_location('staging','stg_field_master'), format='parquet', options={'compression':'zstd'}) }}
select upper(trim(cast(field_id as varchar))) as field_id, cast(field_name as varchar) as field_name,
       cast(field_type as varchar) as field_type, cast(water_depth_m as integer) as water_depth_m,
       cast(first_oil_date as date) as first_oil_date,
       cast(realisation_diff_usd_bbl as decimal(10,2)) as realisation_diff_usd_bbl,
       cast(spread_rate_usd_day as decimal(18,2)) as spread_rate_usd_day
from {{ source('bronze','field_master') }}
qualify row_number() over (partition by field_id order by ingest_ts desc, batch_id desc) = 1
