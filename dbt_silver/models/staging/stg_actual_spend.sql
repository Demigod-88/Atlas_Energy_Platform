{{ config(materialized='external', location=silver_location('staging','stg_actual_spend'), format='parquet', options={'compression':'zstd'}) }}
select cast(posting_id as varchar) as posting_id, cast(well_id as varchar) as well_id,
       upper(trim(cast(phase_code as varchar))) as phase_code,
       upper(trim(cast(cost_category as varchar))) as cost_category,
       cast(posting_date as date) as posting_date,
       cast(amount_usd as decimal(18,2)) as amount_usd,
       try_cast(hours as decimal(12,2)) as hours,
       try_cast(rate_usd_hr as decimal(12,2)) as rate_usd_hr
from {{ source('bronze','actual_spend') }}
qualify row_number() over (partition by posting_id order by ingest_ts desc, batch_id desc) = 1
