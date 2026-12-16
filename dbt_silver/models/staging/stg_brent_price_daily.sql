{{ config(materialized='external', location=silver_location('staging','stg_brent_price_daily'), format='parquet', options={'compression':'zstd'}) }}
select cast("Date" as date) as price_date, cast("Price" as decimal(12,4)) as brent_usd_per_bbl,
       cast(source_file as varchar) as source_file
from {{ source('bronze','brent_price_daily') }}
qualify row_number() over (partition by "Date" order by ingest_ts desc, batch_id desc) = 1
