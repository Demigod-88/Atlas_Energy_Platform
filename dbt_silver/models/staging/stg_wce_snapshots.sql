{{ config(materialized='external', location=silver_location('staging','stg_wce_snapshots'), format='parquet', options={'compression':'zstd'}) }}
select cast(well_id as varchar) as well_id, upper(trim(cast(phase_code as varchar))) as phase_code,
       upper(trim(cast(cost_category as varchar))) as cost_category,
       cast(snapshot_date as date) as snapshot_date, cast(snapshot_seq as integer) as snapshot_seq,
       cast(wce_amount_usd as decimal(18,2)) as wce_amount_usd,
       cast(well_pct_complete as decimal(5,2)) as well_pct_complete
from {{ source('bronze','wce_snapshots') }}
qualify row_number() over (partition by well_id, phase_code, cost_category, snapshot_seq
                           order by ingest_ts desc, batch_id desc) = 1
