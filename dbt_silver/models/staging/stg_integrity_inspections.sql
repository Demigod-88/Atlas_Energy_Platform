{{ config(materialized='external', location=silver_location('staging','stg_integrity_inspections'), format='parquet', options={'compression':'zstd'}) }}
select cast(inspection_id as varchar) as inspection_id, cast(well_id as varchar) as well_id,
       lower(trim(cast(inspection_type as varchar))) as inspection_type,
       cast(inspection_date as date) as inspection_date, cast(due_date as date) as due_date,
       lower(trim(cast(result as varchar))) as result
from {{ source('bronze','well_integrity_inspections') }}
qualify row_number() over (partition by inspection_id order by ingest_ts desc, batch_id desc) = 1
