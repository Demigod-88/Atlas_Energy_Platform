{{ config(materialized='external', location=silver_location('staging','stg_afe_header_revisions'), format='parquet', options={'compression':'zstd'}) }}
select cast(afe_id as varchar) as afe_id, cast(well_id as varchar) as well_id,
       cast(revision_no as integer) as revision_no, cast(revision_date as date) as revision_date,
       cast(approved_amount_usd as decimal(18,2)) as approved_amount_usd,
       lower(trim(cast(revision_type as varchar))) as revision_type, cast(reason as varchar) as reason
from {{ source('bronze','afe_header_revisions') }}
qualify row_number() over (partition by afe_id, revision_no order by ingest_ts desc, batch_id desc) = 1
