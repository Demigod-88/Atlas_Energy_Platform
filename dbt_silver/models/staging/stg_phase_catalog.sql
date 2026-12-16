{{ config(materialized='external', location=silver_location('staging','stg_phase_catalog'), format='parquet', options={'compression':'zstd'}) }}
select
    upper(trim(cast(phase_code as varchar))) as phase_code,
    trim(cast(phase_name as varchar)) as phase_name,
    upper(trim(cast(category as varchar))) as category,
    cast(sequence_no as integer) as sequence_no,
    upper(trim(cast(applies_to_types as varchar))) as applies_to_types
from {{ source('bronze','phase_catalog') }}
qualify row_number() over (partition by phase_code order by ingest_ts desc, batch_id desc) = 1
