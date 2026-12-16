{{ config(materialized='external', location=silver_location('staging','stg_completion_design_catalog'), format='parquet', options={'compression':'zstd'}) }}
select upper(trim(cast(design_code as varchar))) as design_code,
       cast(design_name as varchar) as design_name, lower(trim(cast(well_role as varchar))) as well_role,
       cast(zone_count as integer) as zone_count, lower(trim(cast(tubing_type as varchar))) as tubing_type,
       cast(design_description as varchar) as design_description
from {{ source('bronze','completion_design_catalog') }}
qualify row_number() over (partition by design_code order by ingest_ts desc, batch_id desc) = 1
